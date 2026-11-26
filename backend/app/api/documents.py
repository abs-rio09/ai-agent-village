"""Documents API (docs/SPEC.md §12, M6 Part A): upload, list, show, download, delete.

Login is required (like everything under /api) and the app's same-origin check covers the
POST and DELETE. Uploads are checked by extension AND content, at most MAX_DOCUMENT_BYTES, and
the same file (sha256) is stored once. Text extraction happens later in the task worker.
Deleting a file needs the Chairman's approval in the Approval Center.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import approvals, audit, documents
from app.db import as_utc, get_session
from app.models import Approval, Document, Office, UnionUnit, Upazila, Ward
from app.security import AuthContext, current_auth

router = APIRouter(prefix="/documents", tags=["documents"])


class UnitRef(BaseModel):
    id: int
    name: str


class DocumentOut(BaseModel):
    id: int
    title: str
    original_filename: str
    mime: str
    ext: str
    size_bytes: int
    sha256: str
    upazila: UnitRef | None
    office: UnitRef | None
    extract_status: str  # pending | ok | empty | failed
    extract_error: str | None
    page_count: int | None
    text_chars: int | None
    uploaded_by: str
    created_at: datetime
    delete_approval_id: int | None  # an open delete request, if any


class DocumentDetail(DocumentOut):
    extracted_text: str | None


class DeleteRequested(BaseModel):
    status: str  # "pending_approval"
    approval_id: int
    task_id: int


class DocumentLimits(BaseModel):
    max_bytes: int
    allowed_extensions: list[str]


def _open_deletes(db: Session, ids: set[int]) -> dict[int, int]:
    if not ids:
        return {}
    rows = db.execute(
        select(Approval.id, Approval.args).where(
            Approval.tool_key == documents.DELETE_ACTION,
            Approval.status.in_((approvals.PENDING, approvals.APPROVED)),
            Approval.executed_at.is_(None),
        )
    ).all()
    found: dict[int, int] = {}
    for approval_id, args in rows:
        document_id = (args or {}).get("document_id")
        if isinstance(document_id, int) and document_id in ids:
            found.setdefault(document_id, approval_id)
    return found


def _out(db: Session, rows: list[Document], detail: bool = False) -> list[Any]:
    upazila_ids = {row.upazila_id for row in rows if row.upazila_id is not None}
    office_ids = {row.office_id for row in rows if row.office_id is not None}
    upazilas = dict(db.execute(select(Upazila.id, Upazila.name).where(Upazila.id.in_(upazila_ids))).all()) if upazila_ids else {}
    offices = dict(db.execute(select(Office.id, Office.name).where(Office.id.in_(office_ids))).all()) if office_ids else {}
    deletes = _open_deletes(db, {row.id for row in rows})
    result = []
    for row in rows:
        values: dict[str, Any] = dict(
            id=row.id,
            title=row.title,
            original_filename=row.original_filename,
            mime=row.mime,
            ext=row.ext,
            size_bytes=row.size_bytes,
            sha256=row.sha256,
            upazila=UnitRef(id=row.upazila_id, name=upazilas[row.upazila_id]) if row.upazila_id in upazilas else None,
            office=UnitRef(id=row.office_id, name=offices[row.office_id]) if row.office_id in offices else None,
            extract_status=row.extract_status,
            extract_error=row.extract_error,
            page_count=row.page_count,
            text_chars=len(row.extracted_text) if row.extracted_text is not None else None,
            uploaded_by=row.uploaded_by,
            created_at=as_utc(row.created_at),
            delete_approval_id=deletes.get(row.id),
        )
        result.append(DocumentDetail(**values, extracted_text=row.extracted_text) if detail else DocumentOut(**values))
    return result


def _get(db: Session, document_id: int) -> Document:
    row = db.get(Document, document_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return row


def _unprocessable(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=message)


def _office_upazila(db: Session, office: Office) -> int | None:
    """The Upazila an office belongs to (None for Central Administration)."""
    if office.ward_id is None:
        return None
    return db.execute(
        select(UnionUnit.upazila_id).join(Ward, Ward.union_id == UnionUnit.id).where(Ward.id == office.ward_id)
    ).scalar_one_or_none()


def _placement(db: Session, upazila_id: int | None, office_id: int | None) -> tuple[int | None, int | None]:
    """Check the optional Upazila / Office. Given only an Office, its Upazila is filled in."""
    if upazila_id is not None and db.get(Upazila, upazila_id) is None:
        raise _unprocessable(f"Upazila #{upazila_id} does not exist.")
    if office_id is None:
        return upazila_id, None
    office = db.get(Office, office_id)
    if office is None:
        raise _unprocessable(f"Office #{office_id} does not exist.")
    office_upazila = _office_upazila(db, office)
    if upazila_id is not None and office_upazila != upazila_id:
        raise _unprocessable(f"Office '{office.name}' does not belong to Upazila #{upazila_id}.")
    return office_upazila, office_id


@router.get("/limits", response_model=DocumentLimits)
def limits() -> DocumentLimits:
    return DocumentLimits(max_bytes=documents.MAX_DOCUMENT_BYTES, allowed_extensions=list(documents.ALLOWED_EXTENSIONS))


@router.get("", response_model=list[DocumentOut])
def list_documents(
    upazila_id: int | None = Query(default=None),
    office_id: int | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_session),
) -> list[DocumentOut]:
    """Newest first. The extracted text is only in GET /api/documents/{id}."""
    query = select(Document).order_by(Document.id.desc()).limit(limit)
    if upazila_id is not None:
        query = query.where(Document.upazila_id == upazila_id)
    if office_id is not None:
        query = query.where(Document.office_id == office_id)
    return _out(db, list(db.execute(query).scalars()))


@router.post("", status_code=status.HTTP_201_CREATED, response_model=DocumentOut)
def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None, max_length=400),
    upazila_id: int | None = Form(default=None),
    office_id: int | None = Form(default=None),
    auth: AuthContext = Depends(current_auth),
    db: Session = Depends(get_session),
) -> Any:
    filename = documents.clean_filename(file.filename or "")
    ext = documents.extension_of(file.filename or "")
    if ext is None:
        allowed = ", ".join(f".{item}" for item in documents.ALLOWED_EXTENSIONS)
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=f"Only {allowed} files can be uploaded.")
    placed_upazila, placed_office = _placement(db, upazila_id, office_id)
    clean_title = " ".join((title or "").split())[:200] or documents.default_title(filename)

    try:
        staged = documents.stage_upload(file.file, ext)
    except documents.UploadRejected as exc:
        raise HTTPException(status_code=exc.status, detail=exc.message) from None
    try:
        documents.check_content(ext, staged.temp)
        if staged.size == 0:
            raise documents.UploadRejected(422, "The file is empty.")
        existing = documents.find_by_sha256(db, staged.sha256)
        if existing is not None:
            staged.discard()
            return JSONResponse(
                status_code=status.HTTP_409_CONFLICT,
                content={"detail": f"This file is already stored as document #{existing.id} “{existing.title}”.", "existing_id": existing.id},
            )
        row = Document(
            title=clean_title,
            original_filename=filename,
            mime=documents.MIME_TYPES[ext],
            ext=ext,
            size_bytes=staged.size,
            sha256=staged.sha256,
            storage_path=staged.storage_path,
            upazila_id=placed_upazila,
            office_id=placed_office,
            extract_status=documents.PENDING,
            uploaded_by=audit.chairman(auth.user.username),
        )
        db.add(row)
        db.flush()
        audit.record(
            db,
            "document.uploaded",
            actor=audit.chairman(auth.user.username),
            summary=f"Uploaded document #{row.id} '{row.title}' ({filename}, {documents.human_size(staged.size)}).",
            details={"document_id": row.id, "file": filename, "size_bytes": staged.size, "sha256": staged.sha256},
        )
        staged.publish()  # the file is in place before the row becomes visible
        try:
            db.commit()
        except IntegrityError:  # the same file, uploaded at the same moment
            db.rollback()
            staged.final.unlink(missing_ok=True)
            existing = documents.find_by_sha256(db, staged.sha256)
            return JSONResponse(
                status_code=status.HTTP_409_CONFLICT,
                content={"detail": "This file is already stored.", "existing_id": existing.id if existing else None},
            )
        except BaseException:
            staged.final.unlink(missing_ok=True)
            raise
    except documents.UploadRejected as exc:
        staged.discard()
        raise HTTPException(status_code=exc.status, detail=exc.message) from None
    except BaseException:
        staged.discard()
        raise
    return _out(db, [row])[0]


@router.get("/{document_id}", response_model=DocumentDetail)
def get_document(document_id: int, db: Session = Depends(get_session)) -> DocumentDetail:
    return _out(db, [_get(db, document_id)], detail=True)[0]


@router.get("/{document_id}/download")
def download_document(
    document_id: int, auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)
) -> FileResponse:
    row = _get(db, document_id)
    try:
        path = documents.resolve_storage(row.storage_path)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The stored file is missing.") from None
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The stored file is missing.")
    audit.record(
        db,
        "document.downloaded",
        actor=audit.chairman(auth.user.username),
        summary=f"Downloaded document #{row.id} '{row.title}'.",
        details={"document_id": row.id, "file": row.original_filename},
    )
    db.commit()
    return FileResponse(
        path,
        media_type=row.mime,
        filename=row.original_filename,
        content_disposition_type="attachment",
        headers={"Cache-Control": "no-store"},
    )


@router.delete("/{document_id}", status_code=status.HTTP_202_ACCEPTED, response_model=DeleteRequested)
def delete_document(
    document_id: int, auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)
) -> Any:
    """Deleting a file is sensitive: this only asks for the Chairman's approval. The file stays
    until the request is approved in the Approval Center."""
    row = _get(db, document_id)
    open_request = documents.pending_delete(db, row.id)
    if open_request is not None:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": f"A delete request for this document is already open (approval #{open_request.id}).", "approval_id": open_request.id},
        )
    approval = documents.request_delete(db, row, auth.user.username)
    db.commit()
    return DeleteRequested(status="pending_approval", approval_id=approval.id, task_id=approval.task_id)
