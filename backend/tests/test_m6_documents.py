"""M6 Part A: documents — upload, storage, text extraction, download, delete through approval."""

from __future__ import annotations

import io
import re
import sqlite3
import time
import zipfile
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from fastapi.testclient import TestClient

from app import documents, live
from app.config import get_settings
from app.dbcheck import alembic_config, check
from app.documents import MAX_DOCUMENT_BYTES, MAX_EXTRACTED_TEXT_BYTES
from app.task_runner import TaskWorker, drain
from tests.conftest import BASE_URL
from tests.test_m2_org import api, make_upazila, ok, study  # noqa: F401  (api is a fixture)
from tests.test_m3_agents import rows
from tests.test_m4_tools import audit_rows

# ---------------------------------------------------------------- fixture files, made here


def make_pdf(text: str | None) -> bytes:
    """A one-page PDF. With `text` it has a text layer; without, the page only draws a filled
    rectangle — like a scanned page, there is nothing to extract."""
    content = f"BT /F1 18 Tf 20 100 Td ({text}) Tj ET".encode() if text else b"0 0 0 rg 20 20 200 150 re f"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def make_docx(*paragraphs: str) -> bytes:
    import docx

    document = docx.Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "cell one"
    table.rows[0].cells[1].text = "cell two"
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


BROKEN_PDF = b"%PDF-1.7\n1 0 obj << /Type /Catalog /Pages 9 0 R >>\nthis is not a real pdf at all\n"


# ---------------------------------------------------------------- helpers


def upload(api: TestClient, name: str, data: bytes, **form: Any) -> Any:  # noqa: F811
    fields = {key: str(value) for key, value in form.items()}
    return api.post("/api/documents", files={"file": (name, data, "application/octet-stream")}, data=fields)


def uploaded(api: TestClient, name: str, data: bytes, **form: Any) -> dict[str, Any]:  # noqa: F811
    return ok(upload(api, name, data, **form), 201)


def doc(api: TestClient, document_id: int) -> dict[str, Any]:  # noqa: F811
    return ok(api.get(f"/api/documents/{document_id}"))


def stored_files() -> list[Path]:
    root = get_settings().documents_path
    return sorted(path for path in root.rglob("*") if path.is_file()) if root.exists() else []


def path_of(document_id: int) -> Path:
    (storage,) = rows("SELECT storage_path FROM document WHERE id = ?", document_id)[0]
    return get_settings().documents_path / storage


def an_office(api: TestClient) -> tuple[int, int]:  # noqa: F811
    """(upazila id, office id) of a ward office in a generated Study Upazila."""
    upazila = study(api)
    ok(api.post(f"/api/upazilas/{upazila['id']}/generate-standard"))
    office_id, upazila_id = rows(
        "SELECT office.id, union_unit.upazila_id FROM office JOIN ward ON ward.id = office.ward_id "
        "JOIN union_unit ON union_unit.id = ward.union_id ORDER BY office.id LIMIT 1"
    )[0]
    return upazila_id, office_id


# ---------------------------------------------------------------- the four types


@pytest.mark.parametrize(
    ("name", "data", "phrase", "pages"),
    [
        ("report.pdf", make_pdf("Harvest plan 2026"), "Harvest plan 2026", 1),
        ("letter.docx", make_docx("Dear Chairman,", "The well is fixed."), "The well is fixed.", None),
        ("notes.txt", "Rice: 40 sacks\nলাল শাক: 3 kg\n".encode(), "লাল শাক", None),
        ("readme.md", b"# Village\n\n* item one\n", "# Village", None),
    ],
)
def test_each_allowed_type_uploads_extracts_and_downloads(api: TestClient, name: str, data: bytes, phrase: str, pages: int | None) -> None:  # noqa: F811
    row = uploaded(api, name, data)
    assert row["extract_status"] == "pending" and row["original_filename"] == name and row["size_bytes"] == len(data)
    assert row["ext"] == name.rsplit(".", 1)[1] and row["title"] == name.rsplit(".", 1)[0]
    assert drain() >= 1
    detail = doc(api, row["id"])
    assert detail["extract_status"] == "ok", detail["extract_error"]
    assert phrase in detail["extracted_text"] and detail["page_count"] == pages
    if name.endswith(".docx"):
        assert "cell one\tcell two" in detail["extracted_text"]
    # the list does not carry the text
    listed = ok(api.get("/api/documents"))
    assert [item["id"] for item in listed] == [row["id"]] and "extracted_text" not in listed[0]

    download = api.get(f"/api/documents/{row['id']}/download")
    assert download.status_code == 200 and download.content == data
    assert download.headers["content-disposition"].startswith("attachment;") and name in download.headers["content-disposition"]
    assert download.headers["x-content-type-options"] == "nosniff"

    # stored as <yyyy>/<mm>/<uuid>.<ext>, mode 600, the user's name nowhere in the path
    (file,) = stored_files()
    relative = file.relative_to(get_settings().documents_path).as_posix()
    assert re.fullmatch(r"\d{4}/\d{2}/[0-9a-f]{32}\.(pdf|docx|txt|md)", relative)
    assert file.stat().st_mode & 0o777 == 0o600
    assert file.read_bytes() == data
    assert get_settings().documents_path == get_settings().db_file.parent / "documents"


def test_title_and_upload_audit(api: TestClient) -> None:  # noqa: F811
    row = uploaded(api, "a.txt", b"hello", title="  Monthly   accounts ")
    assert row["title"] == "Monthly accounts" and row["uploaded_by"].startswith("chairman:")
    api.get(f"/api/documents/{row['id']}/download")
    actions = [entry["action"] for entry in audit_rows("action LIKE 'document.%'")]
    assert actions == ["document.uploaded", "document.downloaded"]


# ---------------------------------------------------------------- refused uploads


@pytest.mark.parametrize(
    ("name", "data", "code"),
    [
        ("program.exe", b"MZ\x90\x00", 415),
        ("photo.png", b"\x89PNG\r\n", 415),
        ("noext", b"hello", 415),
        ("fake.pdf", b"just some text pretending", 415),  # fake magic bytes
        ("fake.docx", b"plain text, not a zip", 415),
        ("zip.docx", b"PK\x03\x04" + b"\x00" * 40, 415),  # a zip header, but no Word document
        ("binary.txt", b"\x7fELF\x02\x01\x01", 415),
        ("nul.md", b"text\x00with a NUL", 415),
        ("pdf-as.txt", make_pdf("x"), 415),
        ("empty.txt", b"", 422),
    ],
)
def test_wrong_type_or_content_is_refused(api: TestClient, name: str, data: bytes, code: int) -> None:  # noqa: F811
    response = upload(api, name, data)
    assert response.status_code == code, response.text
    assert isinstance(response.json()["detail"], str)
    assert rows("SELECT COUNT(*) FROM document") == [(0,)] and stored_files() == []


def test_oversize_is_413_and_nothing_is_left_on_disk(api: TestClient) -> None:  # noqa: F811
    # just over the limit: passes the Content-Length guard, refused while it is being stored
    response = upload(api, "big.txt", b"a" * (MAX_DOCUMENT_BYTES + 1))
    assert response.status_code == 413 and "20 MB" in response.json()["detail"]
    # far over: refused by the guard before the body is read
    response = upload(api, "bigger.txt", b"a" * (MAX_DOCUMENT_BYTES + 200 * 1024))
    assert response.status_code == 413
    assert rows("SELECT COUNT(*) FROM document") == [(0,)] and stored_files() == []
    # exactly the limit is fine
    assert uploaded(api, "max.txt", b"b" * MAX_DOCUMENT_BYTES)["size_bytes"] == MAX_DOCUMENT_BYTES


def test_upload_without_content_length_is_refused(api: TestClient) -> None:  # noqa: F811
    def body() -> Any:
        yield b"--x\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.txt\"\r\n\r\nhi\r\n--x--\r\n"

    response = api.post("/api/documents", content=body(), headers={"Content-Type": "multipart/form-data; boundary=x"})
    assert response.status_code == 411


def test_duplicate_is_409_with_the_existing_id(api: TestClient) -> None:  # noqa: F811
    first = uploaded(api, "a.txt", b"same bytes")
    response = upload(api, "other-name.md", b"same bytes")
    assert response.status_code == 409 and response.json()["existing_id"] == first["id"]
    assert len(stored_files()) == 1 and rows("SELECT COUNT(*) FROM document") == [(1,)]


@pytest.mark.parametrize("name", ["../../../../etc/evil.txt", "..\\..\\windows\\evil.txt", "/tmp/evil.txt"])
def test_path_traversal_filename_is_stored_safely(api: TestClient, name: str) -> None:  # noqa: F811
    row = uploaded(api, name, f"payload {name!r}".encode())
    assert row["original_filename"] == "evil.txt"
    (file,) = stored_files()
    assert file.resolve().is_relative_to(get_settings().documents_path.resolve())
    assert "evil" not in file.name
    assert not (get_settings().documents_path.parent / "etc").exists()
    download = api.get(f"/api/documents/{row['id']}/download")
    assert download.status_code == 200 and "evil.txt" in download.headers["content-disposition"]


def test_clean_filename_drops_paths_and_control_characters() -> None:
    assert documents.clean_filename("ev\x00il\n.txt") == "evil.txt"
    assert documents.clean_filename("..") == "document"
    assert documents.clean_filename("a/b/../") == "document"
    long = documents.clean_filename("x" * 400 + ".pdf")
    assert len(long) == 255 and long.endswith(".pdf")
    assert documents.extension_of("REPORT.PDF") == "pdf" and documents.extension_of("a.pdf.exe") is None


def test_cross_origin_upload_is_refused(api: TestClient) -> None:  # noqa: F811
    response = api.post(
        "/api/documents", files={"file": ("a.txt", b"x")}, headers={"Origin": "http://127.0.0.1:9999"}
    )
    assert response.status_code == 403 and stored_files() == []


# ---------------------------------------------------------------- Upazila / Office


def test_upazila_and_office_are_checked_and_filterable(api: TestClient) -> None:  # noqa: F811
    upazila_id, office_id = an_office(api)
    other = make_upazila(api, "Garden")
    (central,) = rows("SELECT id FROM office WHERE kind = 'central'")[0]

    assert upload(api, "a.txt", b"1", upazila_id=9999).status_code == 422
    assert upload(api, "a.txt", b"1", office_id=9999).status_code == 422
    assert upload(api, "a.txt", b"1", upazila_id=other["id"], office_id=office_id).status_code == 422  # mismatch
    assert upload(api, "a.txt", b"1", upazila_id=upazila_id, office_id=central).status_code == 422
    assert stored_files() == []

    both = uploaded(api, "both.txt", b"2", upazila_id=upazila_id, office_id=office_id)
    office_only = uploaded(api, "office.txt", b"3", office_id=office_id)  # its Upazila is filled in
    upazila_only = uploaded(api, "upazila.txt", b"4", upazila_id=other["id"])
    loose = uploaded(api, "loose.txt", b"5")
    hq = uploaded(api, "hq.txt", b"6", office_id=central)
    assert both["upazila"]["id"] == upazila_id and both["office"]["id"] == office_id and both["office"]["name"]
    assert office_only["upazila"]["id"] == upazila_id
    assert loose["upazila"] is None and loose["office"] is None
    assert hq["upazila"] is None and hq["office"]["id"] == central

    ids = lambda query: {item["id"] for item in ok(api.get(f"/api/documents{query}"))}  # noqa: E731
    assert ids(f"?upazila_id={upazila_id}") == {both["id"], office_only["id"]}
    assert ids(f"?office_id={office_id}") == {both["id"], office_only["id"]}
    assert ids(f"?upazila_id={other['id']}") == {upazila_only["id"]}
    assert len(ids("")) == 5

    # deleting the Upazila keeps the documents and their files, only the link is gone
    ok(api.request("DELETE", f"/api/upazilas/{upazila_id}", json={"confirm_name": "Study Upazila"}))
    kept = doc(api, both["id"])
    assert kept["upazila"] is None and kept["office"] is None and len(stored_files()) == 5


# ---------------------------------------------------------------- extraction


def test_broken_pdf_fails_scanned_pdf_is_empty_and_the_queue_goes_on(api: TestClient) -> None:  # noqa: F811
    broken = uploaded(api, "broken.pdf", BROKEN_PDF)
    scanned = uploaded(api, "scan.pdf", make_pdf(None))
    good = uploaded(api, "good.txt", b"still working")
    drain()
    broken, scanned, good = doc(api, broken["id"]), doc(api, scanned["id"]), doc(api, good["id"])
    assert broken["extract_status"] == "failed" and broken["extract_error"].startswith("Could not read the PDF")
    assert len(broken["extract_error"]) < 120 and broken["extracted_text"] is None
    assert scanned["extract_status"] == "empty" and scanned["page_count"] == 1 and "OCR" in scanned["extract_error"]
    assert good["extract_status"] == "ok"
    # a broken document can still be downloaded as it was uploaded
    assert api.get(f"/api/documents/{broken['id']}/download").content == BROKEN_PDF
    # and a task sent afterwards still runs
    task = ok(api.post("/api/tasks", json={"title": "hello"}), 201)
    drain()
    handled = ok(api.get(f"/api/tasks/{task['id']}"))  # the worker got to it: finished, or (no agent
    assert handled["status"] in ("SUCCEEDED", "FAILED") or handled["kind"] == "general"  # matched) held open, DEV-ROUTE-01


def test_cut_docx_is_refused_and_bad_xml_docx_fails(api: TestClient) -> None:  # noqa: F811
    real = make_docx("x")
    assert upload(api, "cut.docx", real[: len(real) // 2]).status_code == 415  # no zip directory
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<<< not xml")
    broken = uploaded(api, "bad.docx", buffer.getvalue())
    blank = uploaded(api, "blank.txt", b"   \n\t \n")
    drain()
    assert doc(api, broken["id"])["extract_status"] == "failed"
    assert doc(api, broken["id"])["extract_error"].startswith("Could not read the Word document")
    assert doc(api, blank["id"])["extract_status"] == "empty"


def test_unexpected_extraction_error_marks_failed_and_worker_survives(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    first = uploaded(api, "a.txt", b"one")
    second = uploaded(api, "b.txt", b"two")

    def explode(_db: Any, _document_id: int) -> None:
        raise RuntimeError("bug")

    monkeypatch.setattr(documents, "extract_one", explode)
    drain(limit=1)
    assert doc(api, first["id"])["extract_status"] == "failed"
    assert "Internal error" in doc(api, first["id"])["extract_error"]
    monkeypatch.undo()
    drain()
    assert doc(api, second["id"])["extract_status"] == "ok"


def test_real_worker_thread_extracts_and_keeps_running(api: TestClient) -> None:  # noqa: F811
    worker = TaskWorker(poll_seconds=0.05)
    worker.start()
    try:
        ids = [uploaded(api, "broken.pdf", BROKEN_PDF)["id"], uploaded(api, "fine.md", b"# fine")["id"]]
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and any(doc(api, item)["extract_status"] == "pending" for item in ids):
            time.sleep(0.05)
        assert [doc(api, item)["extract_status"] for item in ids] == ["failed", "ok"]
        assert worker.running
    finally:
        worker.stop()


def test_text_is_capped_at_2_mb(api: TestClient) -> None:  # noqa: F811
    row = uploaded(api, "long.txt", ("ab" * (MAX_EXTRACTED_TEXT_BYTES)).encode())  # 4 MB
    drain()
    detail = doc(api, row["id"])
    assert detail["extract_status"] == "ok" and "cut at 2 MB" in detail["extract_error"]
    assert len(detail["extracted_text"].encode()) == MAX_EXTRACTED_TEXT_BYTES


def test_invalid_utf8_text_is_read_with_replacement(api: TestClient) -> None:  # noqa: F811
    row = uploaded(api, "latin.txt", "café".encode("latin-1"))
    drain()
    assert doc(api, row["id"])["extracted_text"] == "caf�"


def test_pending_documents_survive_a_restart(migrated: Path) -> None:
    from app.main import create_app
    from tests.test_m2_org import do_setup

    with TestClient(create_app(), base_url=BASE_URL) as client:
        do_setup(client)
        done = uploaded(client, "done.txt", b"done")
        drain()
        waiting = uploaded(client, "waiting.txt", b"waiting")
        cookies = dict(client.cookies)
    with TestClient(create_app(), base_url=BASE_URL, cookies=cookies) as client:  # a new process
        listed = {item["id"]: item["extract_status"] for item in ok(client.get("/api/documents"))}
        assert listed == {done["id"]: "ok", waiting["id"]: "pending"}
        drain()
        assert doc(client, waiting["id"])["extract_status"] == "ok"


# ---------------------------------------------------------------- sessions and live hints


def test_every_document_route_needs_a_session(api: TestClient) -> None:  # noqa: F811
    row = uploaded(api, "a.txt", b"secret text")
    api.cookies.clear()
    for method, path in [
        ("GET", "/api/documents"),
        ("GET", "/api/documents/limits"),
        ("GET", f"/api/documents/{row['id']}"),
        ("GET", f"/api/documents/{row['id']}/download"),
        ("DELETE", f"/api/documents/{row['id']}"),
    ]:
        response = api.request(method, path)
        assert response.status_code == 401, (method, path)
        assert "secret" not in response.text
    assert upload(api, "b.txt", b"new").status_code == 401
    assert rows("SELECT COUNT(*) FROM document") == [(1,)] and len(stored_files()) == 1


def test_uploads_and_extraction_publish_the_documents_topic(api: TestClient) -> None:  # noqa: F811
    seen: list[frozenset[str]] = []
    remove = live.on_commit(seen.append)
    try:
        uploaded(api, "a.txt", b"x")
        assert any("documents" in topics for topics in seen)
        seen.clear()
        drain()
        assert any("documents" in topics for topics in seen)
    finally:
        remove()
    assert "documents" in live.TOPICS and live.TABLE_TOPICS["document"] == ("documents",)


# ---------------------------------------------------------------- delete needs approval


def test_delete_waits_for_approval_then_removes_file_and_row(api: TestClient) -> None:  # noqa: F811
    row = uploaded(api, "minutes.docx", make_docx("Meeting minutes"))
    drain()
    file = path_of(row["id"])

    requested = ok(api.delete(f"/api/documents/{row['id']}"), 202)
    assert requested["status"] == "pending_approval"
    drain()  # nothing runs without the decision
    assert file.exists() and doc(api, row["id"])["delete_approval_id"] == requested["approval_id"]
    again = api.delete(f"/api/documents/{row['id']}")
    assert again.status_code == 409 and again.json()["approval_id"] == requested["approval_id"]

    (approval,) = ok(api.get("/api/approvals?status=PENDING"))
    assert approval["id"] == requested["approval_id"] and approval["agent"] is None
    assert approval["requested_by"] == "chairman" and approval["tool_name"] == "Delete a document"
    assert "minutes" in approval["action"] and approval["risk_info"].startswith("Irreversible")
    assert ok(api.get("/api/approvals/pending-count"))["pending"] == 1
    task = ok(api.get(f"/api/tasks/{requested['task_id']}"))
    assert task["status"] == "WAITING_APPROVAL"

    ok(api.post(f"/api/approvals/{approval['id']}/approve", json={"note": "old"}))
    assert file.exists()  # the worker does it, not the request
    drain()
    assert not file.exists() and stored_files() == []
    assert api.get(f"/api/documents/{row['id']}").status_code == 404 and ok(api.get("/api/documents")) == []
    task = ok(api.get(f"/api/tasks/{requested['task_id']}"))
    assert task["status"] == "SUCCEEDED" and "Deleted document" in task["output"]
    done = ok(api.get(f"/api/approvals/{approval['id']}"))
    assert done["status"] == "APPROVED" and done["executed_at"] and "Deleted" in done["result"]
    actions = [entry["action"] for entry in audit_rows("action LIKE 'document.%' OR action LIKE 'approval.%'")]
    assert actions == ["document.uploaded", "document.delete_requested", "approval.approved", "document.deleted"]


def test_rejected_or_cancelled_delete_keeps_the_file(api: TestClient) -> None:  # noqa: F811
    row = uploaded(api, "keep.txt", b"keep me")
    file = path_of(row["id"])
    first = ok(api.delete(f"/api/documents/{row['id']}"), 202)
    ok(api.post(f"/api/approvals/{first['approval_id']}/reject", json={}))
    drain()
    assert file.exists() and doc(api, row["id"])["delete_approval_id"] is None
    assert ok(api.get(f"/api/tasks/{first['task_id']}"))["status"] == "FAILED"

    second = ok(api.delete(f"/api/documents/{row['id']}"), 202)  # may be asked again
    ok(api.post(f"/api/tasks/{second['task_id']}/cancel"))
    drain()
    assert file.exists() and ok(api.get(f"/api/approvals/{second['approval_id']}"))["status"] == "CANCELLED"
    assert api.post(f"/api/approvals/{second['approval_id']}/approve", json={}).status_code == 409
    drain()
    assert file.exists() and doc(api, row["id"])["id"] == row["id"]


def test_approved_delete_survives_a_restart(api: TestClient) -> None:  # noqa: F811
    from app.db import get_session_factory
    from app.task_runner import recover_interrupted

    row = uploaded(api, "x.txt", b"x")
    request = ok(api.delete(f"/api/documents/{row['id']}"), 202)
    ok(api.post(f"/api/approvals/{request['approval_id']}/approve", json={}))
    with get_session_factory()() as db:  # the village restarts before the worker got to it
        recover_interrupted(db)
    drain()
    assert stored_files() == [] and ok(api.get("/api/documents")) == []


def test_delete_with_the_file_already_missing(api: TestClient) -> None:  # noqa: F811
    row = uploaded(api, "x.txt", b"x")
    path_of(row["id"]).unlink()
    assert api.get(f"/api/documents/{row['id']}/download").status_code == 404
    request = ok(api.delete(f"/api/documents/{row['id']}"), 202)
    ok(api.post(f"/api/approvals/{request['approval_id']}/approve", json={}))
    drain()
    assert ok(api.get("/api/documents")) == []


def test_delete_of_unknown_document_is_404(api: TestClient) -> None:  # noqa: F811
    assert api.delete("/api/documents/999").status_code == 404
    assert api.get("/api/documents/999/download").status_code == 404


# ---------------------------------------------------------------- migration 0010


def _approval_sql() -> str:
    return rows("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'approval'")[0][0]


def test_0010_adds_documents_and_round_trips(env: Path) -> None:
    config = alembic_config()
    command.upgrade(config, "0009")
    now = "2026-01-01 00:00:00"
    with sqlite3.connect(get_settings().db_file) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(
            "INSERT INTO task (title, description, created_by, assigned_agent_id, depth, priority, input, status, created_at, updated_at, kind) "
            "VALUES ('t', '', 'chairman', NULL, 0, 'normal', '{}', 'WAITING_APPROVAL', ?, ?, 'request')",
            (now, now),
        )
    command.upgrade(config, "0010")
    assert check()["current"] == "0010" and rows("SELECT value FROM app_meta WHERE key = 'schema_version'") == [("10",)]
    sql = _approval_sql()
    assert "ON DELETE CASCADE" in sql and "ck_approval_status" in sql
    assert re.search(r"agent_id INTEGER(,| REFERENCES)", sql) and "agent_id INTEGER NOT NULL" not in sql
    indexes = {name for (name,) in rows("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name IN ('approval', 'document')")}
    assert {"ix_approval_status", "ix_approval_task_id", "ux_document_sha256", "ix_document_upazila_id", "ix_document_office_id"} <= indexes
    assert rows("SELECT COUNT(*) FROM task") == [(1,)]  # task untouched

    # a Chairman's delete request, then downgrade: it goes, the other task stays
    with sqlite3.connect(get_settings().db_file) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(
            "INSERT INTO task (title, description, created_by, depth, priority, input, status, created_at, updated_at, kind) "
            "VALUES ('d', '', 'chairman:x', 0, 'normal', '{}', 'WAITING_APPROVAL', ?, ?, 'document_delete')",
            (now, now),
        )
        connection.execute(
            "INSERT INTO approval (agent_id, task_id, tool_key, args, action, reason, expected_changes, risk_info, status, created_at, continuation) "
            "VALUES (NULL, 2, 'document.delete', '{}', 'a', 'r', 'e', 'k', 'PENDING', ?, '[]')",
            (now,),
        )
    command.downgrade(config, "0009")
    assert rows("SELECT COUNT(*) FROM task") == [(1,)] and rows("SELECT COUNT(*) FROM approval") == [(0,)]
    assert "agent_id INTEGER NOT NULL" in _approval_sql()
    assert rows("SELECT name FROM sqlite_master WHERE name = 'document'") == []
    command.upgrade(config, "0010")
    assert check()["current"] == "0010"


def test_documents_folder_follows_the_setting(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VILLAGE_DOCUMENTS_DIR", str(env / "elsewhere"))
    get_settings.cache_clear()
    assert get_settings().documents_path == env / "elsewhere"
    with pytest.raises(ValueError):
        documents.resolve_storage("../outside.txt")
    get_settings.cache_clear()


def test_stage_upload_cleans_up_on_failure(env: Path) -> None:
    with pytest.raises(documents.UploadRejected):
        documents.stage_upload(io.BytesIO(b"x" * 100), "txt", limit=10)
    assert stored_files() == []

