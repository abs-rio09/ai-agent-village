"""Documents (docs/SPEC.md §12, M6 Part A): checking, storing, extracting and deleting files.

Everything stays on this PC. A file is stored under the documents folder (settings
`documents_path`, by default data/documents) as "<yyyy>/<mm>/<uuid>.<ext>": the user's filename
is never part of a path. Files are written atomically (temp file in the same folder + rename)
with mode 600. Document text is never sent to any AI provider.

Text extraction does not run in the upload request. The task runner's worker thread picks one
`pending` document per step (`extract_next`): PDF with pypdf, DOCX with python-docx, TXT and MD
as UTF-8 with replacement characters. No OCR: a PDF without a text layer is `empty`, not
`failed`. A broken file is `failed` with a short reason; it never stops the worker.

Deleting a file is a sensitive action (SPEC §8): `request_delete` writes a task that waits for an
approval; only after the Chairman approves does the worker remove the file (`carry_out_delete`).
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import unicodedata
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import approvals, audit
from app.config import get_settings
from app.db import utcnow
from app.models import Approval, Document, Task
from app.task_status import SUCCEEDED, WAITING_APPROVAL

log = logging.getLogger("village.documents")

MAX_DOCUMENT_BYTES = 20 * 1024 * 1024  # an upload larger than this is refused with 413
MAX_EXTRACTED_TEXT_BYTES = 2 * 1024 * 1024  # extracted text is cut at this size (UTF-8)
# A DOCX is a zip file: its main XML part may not unpack to more than this (zip bombs).
MAX_DOCX_XML_BYTES = 64 * 1024 * 1024

MIME_TYPES: dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain; charset=utf-8",
    "md": "text/markdown; charset=utf-8",
}
ALLOWED_EXTENSIONS = tuple(MIME_TYPES)

PENDING, OK, EMPTY, FAILED = "pending", "ok", "empty", "failed"
EXTRACT_STATUSES = (PENDING, OK, EMPTY, FAILED)

DELETE_ACTION = "document.delete"  # approval.tool_key of a document delete (not an agent tool)
DELETE_ACTION_NAME = "Delete a document"
DELETE_TASK_KIND = "document_delete"

_CHUNK = 1024 * 1024
# What a text file must not start with: the magic bytes of common binary formats.
_BINARY_MAGIC = (b"%PDF-", b"PK\x03\x04", b"\x7fELF", b"MZ", b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"\xd0\xcf\x11\xe0", b"\x1f\x8b")


class UploadRejected(Exception):
    """The upload cannot be stored. `status` is the HTTP status the API answers with."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


# ---------------------------------------------------------------- names and checks


def extension_of(filename: str) -> str | None:
    """The allowed extension of `filename` (lower case, without the dot), or None."""
    name = clean_filename(filename)
    if "." not in name:
        return None
    ext = name.rsplit(".", 1)[1].lower()
    return ext if ext in MIME_TYPES else None


def clean_filename(filename: str) -> str:
    """The user's filename as harmless display text: the last path part only, no control
    characters, at most 255 characters. It is never used as a path."""
    name = re.split(r"[\\/]", filename or "")[-1]
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip().strip(".").strip()
    if len(name) > 255:
        stem, dot, ext = name.rpartition(".")
        name = (stem[: 254 - len(ext)] + dot + ext) if dot and len(ext) <= 8 else name[:255]
    return name or "document"


def default_title(filename: str) -> str:
    name = clean_filename(filename)
    stem = name.rsplit(".", 1)[0] if "." in name else name
    return (stem.strip() or "Untitled document")[:200]


def check_content(ext: str, path: Path) -> None:
    """The file's first bytes (its "magic") must match its extension. UploadRejected(415)."""
    with path.open("rb") as handle:
        head = handle.read(64 * 1024)
    if ext == "pdf":
        if b"%PDF-" not in head[:1024]:
            raise UploadRejected(415, "This file is not a PDF (it does not start with %PDF-).")
        return
    if ext == "docx":
        if not head.startswith(b"PK\x03\x04"):
            raise UploadRejected(415, "This file is not a Word document (.docx files are zip archives).")
        try:
            with zipfile.ZipFile(path) as archive:
                names = set(archive.namelist())
        except (zipfile.BadZipFile, OSError, ValueError):
            raise UploadRejected(415, "This .docx file is damaged: its zip archive cannot be read.") from None
        if "word/document.xml" not in names:
            raise UploadRejected(415, "This zip file is not a Word document (word/document.xml is missing).")
        return
    # txt / md: plain text. Binary files are refused; any text encoding is read as UTF-8.
    if head.startswith(_BINARY_MAGIC) or b"\x00" in head:
        raise UploadRejected(415, f"This file is not plain text, so it cannot be stored as .{ext}.")


# ---------------------------------------------------------------- storage


def documents_root() -> Path:
    return get_settings().documents_path


def resolve_storage(storage_path: str) -> Path:
    """The absolute path of a stored file. Raises ValueError for anything outside the folder."""
    root = documents_root().resolve()
    path = (root / storage_path).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError("storage path outside the documents folder")
    return path


@dataclass
class StagedFile:
    """An upload written to a temp file next to its final place, not yet visible."""

    storage_path: str  # relative, "<yyyy>/<mm>/<uuid>.<ext>"
    temp: Path
    final: Path
    sha256: str
    size: int

    def publish(self) -> None:
        os.replace(self.temp, self.final)  # atomic on the same filesystem

    def discard(self) -> None:
        self.temp.unlink(missing_ok=True)


def _private_dir(path: Path) -> None:
    path.mkdir(mode=0o700, parents=True, exist_ok=True)


def stage_upload(source: BinaryIO, ext: str, limit: int = MAX_DOCUMENT_BYTES) -> StagedFile:
    """Copy `source` into a mode-600 temp file in its target folder, hashing it on the way.
    UploadRejected(413) — with nothing left behind — when it is larger than `limit`."""
    now = utcnow()
    root = documents_root()
    _private_dir(root)
    folder = root / f"{now:%Y}" / f"{now:%m}"
    _private_dir(folder)
    name = f"{uuid.uuid4().hex}.{ext}"
    temp = folder / f".{name}.part"
    digest = hashlib.sha256()
    size = 0
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as out:
            while chunk := source.read(_CHUNK):
                size += len(chunk)
                if size > limit:
                    raise UploadRejected(413, f"The file is larger than {limit // (1024 * 1024)} MB.")
                digest.update(chunk)
                out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
    return StagedFile(f"{now:%Y}/{now:%m}/{name}", temp, folder / name, digest.hexdigest(), size)


def find_by_sha256(db: Session, sha256: str) -> Document | None:
    return db.execute(select(Document).where(Document.sha256 == sha256)).scalar_one_or_none()


# ---------------------------------------------------------------- extraction


@dataclass
class Extracted:
    status: str
    text: str | None = None
    error: str | None = None
    page_count: int | None = None


def _cap(parts: list[str]) -> tuple[str, bool]:
    text = "\n".join(parts).replace("\x00", "")
    data = text.encode("utf-8", "replace")
    if len(data) <= MAX_EXTRACTED_TEXT_BYTES:
        return text, False
    return data[:MAX_EXTRACTED_TEXT_BYTES].decode("utf-8", "ignore"), True


def _finish(parts: list[str], page_count: int | None = None, cut: bool = False) -> Extracted:
    text, capped = _cap(parts)
    if not text.strip():
        return Extracted(EMPTY, "", "No text found (a scanned page or image needs OCR, which is not available).", page_count)
    note = f"Text cut at {MAX_EXTRACTED_TEXT_BYTES // (1024 * 1024)} MB." if (capped or cut) else None
    return Extracted(OK, text, note, page_count)


def _extract_pdf(path: Path) -> Extracted:
    from pypdf import PdfReader  # imported here: only the worker needs it

    reader = PdfReader(path)
    if reader.is_encrypted:
        try:
            if not reader.decrypt(""):
                return Extracted(FAILED, error="The PDF is password-protected.")
        except Exception:  # noqa: BLE001
            return Extracted(FAILED, error="The PDF is password-protected.")
    pages = reader.pages
    count = len(pages)
    parts: list[str] = []
    size = 0
    for page in pages:
        text = page.extract_text() or ""
        parts.append(text)
        size += len(text.encode("utf-8", "replace"))
        if size > MAX_EXTRACTED_TEXT_BYTES:  # enough: the rest would be cut anyway
            return _finish(parts, count, cut=True)
    return _finish(parts, count)


def _extract_docx(path: Path) -> Extracted:
    with zipfile.ZipFile(path) as archive:
        info = archive.getinfo("word/document.xml")
        if info.file_size > MAX_DOCX_XML_BYTES:
            return Extracted(FAILED, error="The Word document is too large when unpacked.")
    import docx  # python-docx; imported here: only the worker needs it

    document = docx.Document(str(path))
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append("\t".join(cell.text for cell in row.cells))
    return _finish(parts)


def _extract_text(path: Path) -> Extracted:
    data = path.read_bytes()
    text = data.decode("utf-8", "replace")
    return _finish([text.removeprefix("﻿")])


def extract_file(ext: str, path: Path) -> Extracted:
    """Extract the text of one file. Never raises: a broken file is FAILED with a short reason."""
    try:
        if ext == "pdf":
            return _extract_pdf(path)
        if ext == "docx":
            return _extract_docx(path)
        return _extract_text(path)
    except FileNotFoundError:
        return Extracted(FAILED, error="The stored file is missing.")
    except MemoryError:
        return Extracted(FAILED, error="The file needs too much memory to read.")
    except Exception as exc:  # noqa: BLE001  (a broken file must never stop the worker)
        kind = {"pdf": "PDF", "docx": "Word document"}.get(ext, "text file")
        return Extracted(FAILED, error=f"Could not read the {kind} ({type(exc).__name__}).")


def next_pending(db: Session) -> int | None:
    return db.execute(
        select(Document.id).where(Document.extract_status == PENDING).order_by(Document.id).limit(1)
    ).scalar_one_or_none()


def extract_one(db: Session, document_id: int) -> None:
    """The worker's step for one pending document. No transaction is held while reading the
    file; the result is written only if the document is still there and still pending."""
    row = db.get(Document, document_id)
    if row is None or row.extract_status != PENDING:
        return
    ext, storage_path = row.ext, row.storage_path
    db.rollback()  # end the read transaction before the (possibly slow) extraction
    try:
        path = resolve_storage(storage_path)
    except ValueError:
        result = Extracted(FAILED, error="The stored path is not valid.")
    else:
        result = extract_file(ext, path)
    db.execute(
        update(Document)
        .where(Document.id == document_id, Document.extract_status == PENDING)
        .values(
            extract_status=result.status,
            extracted_text=result.text,
            extract_error=(result.error or None) and audit.clean_text(result.error, 300),
            page_count=result.page_count,
        )
        .execution_options(synchronize_session=False)
    )
    db.commit()
    log.info("document %s: text extraction %s", document_id, result.status)


def mark_failed(db: Session, document_id: int, reason: str) -> None:
    """Last resort when extract_one itself broke: never pick this document again."""
    db.rollback()
    db.execute(
        update(Document)
        .where(Document.id == document_id, Document.extract_status == PENDING)
        .values(extract_status=FAILED, extract_error=reason)
        .execution_options(synchronize_session=False)
    )
    db.commit()


# ---------------------------------------------------------------- deleting (needs approval)


def pending_delete(db: Session, document_id: int) -> Approval | None:
    """The open delete request of a document, if there is one."""
    return db.execute(
        select(Approval)
        .where(
            Approval.tool_key == DELETE_ACTION,
            Approval.status.in_((approvals.PENDING, approvals.APPROVED)),
            Approval.executed_at.is_(None),
            func.json_extract(Approval.args, "$.document_id") == document_id,
        )
        .order_by(Approval.id.desc())
        .limit(1)
    ).scalar_one_or_none()


def human_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def request_delete(db: Session, document: Document, username: str) -> Approval:
    """Write a task that waits for the Chairman's approval to delete `document`. Nothing is
    deleted now. The caller commits."""
    actor = audit.chairman(username)
    task = Task(
        title=f"Delete document “{document.title}”"[:200],
        description=f"Remove the file {document.original_filename} and its document entry (requested in the Documents page).",
        created_by=actor,
        assigned_agent_id=None,
        kind=DELETE_TASK_KIND,
        input={"document_id": document.id},
        status=WAITING_APPROVAL,
    )
    db.add(task)
    db.flush()
    approval = Approval(
        agent_id=None,
        task_id=task.id,
        tool_key=DELETE_ACTION,
        args={"document_id": document.id, "title": document.title, "file": document.original_filename},
        action=f"Delete the document “{document.title}” ({document.original_filename}, {human_size(document.size_bytes)})",
        reason="You asked for this in the Documents page.",
        expected_changes="The file is removed from this PC (the documents folder) and the document disappears from the list, together with its extracted text.",
        risk_info="Irreversible. A deleted file can only come back from a backup.",
        status=approvals.PENDING,
        continuation=[],
    )
    db.add(approval)
    db.flush()
    audit.record(
        db,
        "document.delete_requested",
        actor=actor,
        task_id=task.id,
        tool_key=DELETE_ACTION,
        decision="pending",
        summary=f"Asked to delete document #{document.id} '{document.title}'; waiting for approval #{approval.id}.",
        details={"document_id": document.id, "approval_id": approval.id, "file": document.original_filename},
    )
    return approval


def carry_out_delete(db: Session, task: Task, approval: Approval) -> None:
    """The worker's step after the Chairman approved: remove the row and the file, then finish
    the task. The file is removed only once the row's deletion is flushed; if the file cannot be
    removed, everything is rolled back and the task fails (the document stays)."""
    from app import task_runner  # (task_runner imports this module)

    document_id = int((approval.args or {}).get("document_id", 0))
    document = db.get(Document, document_id)
    now = utcnow()
    if document is None:
        summary = f"Document #{document_id} was already gone. Nothing was deleted."
        approval.executed_at, approval.result = now, summary
        task_runner.move_task(db, task, SUCCEEDED, output=summary, error=None)
        db.commit()
        return
    title, filename, storage_path = document.title, document.original_filename, document.storage_path
    db.delete(document)
    summary = f"Deleted document #{document_id} '{title}' ({filename}) and its file."
    approval.executed_at, approval.result = now, summary
    audit.record(
        db,
        "document.deleted",
        actor=approval.decided_by or audit.SYSTEM,
        task_id=task.id,
        tool_key=DELETE_ACTION,
        decision="approved",
        summary=summary,
        details={"document_id": document_id, "approval_id": approval.id, "file": filename},
    )
    if not task_runner.move_task(db, task, SUCCEEDED, output=summary, error=None):
        return  # the task changed meanwhile (cancelled): move_task rolled everything back
    db.flush()
    try:
        resolve_storage(storage_path).unlink(missing_ok=True)
    except (OSError, ValueError) as exc:
        db.rollback()
        log.warning("document %s: could not remove the file (%s)", document_id, type(exc).__name__)
        approval = db.get(Approval, approval.id)  # type: ignore[assignment]
        task = db.get(Task, task.id)  # type: ignore[assignment]
        assert approval is not None and task is not None
        approval.executed_at = utcnow()
        approval.result = f"Not carried out: the file could not be removed ({type(exc).__name__})."
        task_runner._fail(db, task, f"The approved delete was not carried out: the file could not be removed ({type(exc).__name__}).")
        return
    db.commit()
