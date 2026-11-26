import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { MAX_DOCUMENT_BYTES, type DocumentEntry } from "../api";
import { ALL_PAGES, isBuilt } from "../nav";
import DocumentsPage, { formatSize } from "../pages/Documents";
import { GARDEN, MockEventSource, makeTree, mockFetch } from "./helpers";

// M6 Part A: the minimal Documents page — upload with a status, the list follows the "documents"
// hint, clear messages for duplicate and oversize files, delete only asks for an approval.

function makeDoc(overrides: Partial<DocumentEntry> = {}): DocumentEntry {
  return {
    id: 1,
    title: "Harvest plan",
    original_filename: "harvest.pdf",
    mime: "application/pdf",
    ext: "pdf",
    size_bytes: 2048,
    sha256: "a".repeat(64),
    upazila: null,
    office: null,
    extract_status: "pending",
    extract_error: null,
    page_count: null,
    text_chars: null,
    uploaded_by: "chairman:chairman",
    created_at: "2026-11-26T10:00:00Z",
    delete_approval_id: null,
    ...overrides,
  };
}

function renderPage() {
  return render(
    <MemoryRouter>
      <DocumentsPage timezone="UTC" />
    </MemoryRouter>,
  );
}

function pick(name: string, bytes = 10): File {
  return new File(["x".repeat(bytes)], name, { type: "application/octet-stream" });
}

describe("Documents page", () => {
  it("is a built page in the navigation, called Documents", () => {
    const page = ALL_PAGES.find((item) => item.id === "documents");
    expect(page?.label).toBe("Documents");
    expect(page && isBuilt(page)).toBe(true);
  });

  it("uploads a file, shows a status and refreshes the list on the 'documents' hint", async () => {
    let list: DocumentEntry[] = [];
    const routes = {
      "GET /api/documents": () => ({ body: list }),
      "GET /api/org/tree": { body: makeTree([GARDEN]) },
      "POST /api/documents": () => {
        list = [makeDoc()];
        return { status: 201, body: makeDoc() };
      },
    };
    const { callsTo } = mockFetch(routes);
    renderPage();
    expect(await screen.findByText("No documents yet")).toBeInTheDocument();

    await userEvent.upload(screen.getByLabelText("File"), pick("harvest.pdf"));
    await userEvent.click(screen.getByRole("button", { name: "Upload" }));
    await waitFor(() => expect(screen.getByTestId("upload-status")).toHaveTextContent("Uploaded “Harvest plan”"));
    const sent = callsTo("POST /api/documents")[0]?.init?.body;
    expect(sent).toBeInstanceOf(FormData);
    expect((sent as FormData).get("file")).toBeInstanceOf(File);

    const row = await screen.findByRole("row", { name: "Document Harvest plan" });
    expect(within(row).getByTestId("extract-status")).toHaveTextContent("reading text…");
    expect(within(row).getByRole("link", { name: "Download Harvest plan" })).toHaveAttribute("href", "/api/documents/1/download");

    // the worker finished: the server sends a hint, the page asks again — no timer
    list = [makeDoc({ extract_status: "ok", page_count: 3, text_chars: 1200 })];
    const before = callsTo("GET /api/documents").length;
    act(() => MockEventSource.hint("documents"));
    await waitFor(() => expect(within(screen.getByRole("row", { name: "Document Harvest plan" })).getByTestId("extract-status")).toHaveTextContent("text ok"));
    expect(callsTo("GET /api/documents")).toHaveLength(before + 1);
  });

  it("shows failed and empty statuses with their reason", async () => {
    mockFetch({
      "GET /api/documents": {
        body: [
          makeDoc({ id: 1, title: "Broken", extract_status: "failed", extract_error: "Could not read the PDF (PdfReadError)." }),
          makeDoc({ id: 2, title: "Scan", extract_status: "empty", extract_error: "No text found (a scanned page or image needs OCR, which is not available)." }),
        ],
      },
      "GET /api/org/tree": { body: makeTree([]) },
    });
    renderPage();
    const broken = await screen.findByRole("row", { name: "Document Broken" });
    expect(within(broken).getByTestId("extract-status")).toHaveTextContent("failed");
    expect(within(broken).getByText(/PdfReadError/)).toBeInTheDocument();
    expect(within(screen.getByRole("row", { name: "Document Scan" })).getByTestId("extract-status")).toHaveTextContent("no text");
  });

  it("explains a duplicate (409) and an oversize file (413) clearly", async () => {
    let reply = { status: 409, body: { detail: "This file is already stored as document #4 “Plan”.", existing_id: 4 } };
    mockFetch({
      "GET /api/documents": { body: [] },
      "GET /api/org/tree": { body: makeTree([]) },
      "POST /api/documents": () => reply,
    });
    renderPage();
    await screen.findByText("No documents yet");
    await userEvent.upload(screen.getByLabelText("File"), pick("plan.txt"));
    await userEvent.click(screen.getByRole("button", { name: "Upload" }));
    expect(await screen.findByText(/already stored as document #4 “Plan”\. Nothing new was stored\./)).toBeInTheDocument();

    reply = { status: 413, body: { detail: "The file is larger than 20 MB." } } as typeof reply;
    await userEvent.upload(screen.getByLabelText("File"), pick("plan2.txt"));
    await userEvent.click(screen.getByRole("button", { name: "Upload" }));
    expect(await screen.findByText("The file is larger than 20 MB.")).toBeInTheDocument();
  });

  it("refuses a too large or wrong file before sending it", async () => {
    const { callsTo } = mockFetch({ "GET /api/documents": { body: [] }, "GET /api/org/tree": { body: makeTree([]) } });
    renderPage();
    await screen.findByText("No documents yet");
    const big = pick("big.pdf");
    Object.defineProperty(big, "size", { value: MAX_DOCUMENT_BYTES + 1 });
    await userEvent.upload(screen.getByLabelText("File"), big);
    await userEvent.click(screen.getByRole("button", { name: "Upload" }));
    expect(await screen.findByText("“big.pdf” is too large: the limit is 20 MB per file.")).toBeInTheDocument();

    const input = screen.getByLabelText("File") as HTMLInputElement;
    await userEvent.upload(input, pick("tool.exe"), { applyAccept: false });
    await userEvent.click(screen.getByRole("button", { name: "Upload" }));
    expect(await screen.findByText("Only .pdf, .docx, .txt, .md files can be uploaded.")).toBeInTheDocument();
    expect(callsTo("POST /api/documents")).toHaveLength(0);
  });

  it("delete only asks for an approval; the row then says it is waiting", async () => {
    let list = [makeDoc({ extract_status: "ok" })];
    const { callsTo } = mockFetch({
      "GET /api/documents": () => ({ body: list }),
      "GET /api/org/tree": { body: makeTree([]) },
      "DELETE /api/documents/1": () => {
        list = [makeDoc({ extract_status: "ok", delete_approval_id: 7 })];
        return { status: 202, body: { status: "pending_approval", approval_id: 7, task_id: 9 } };
      },
    });
    renderPage();
    const row = await screen.findByRole("row", { name: "Document Harvest plan" });
    await userEvent.click(within(row).getByRole("button", { name: "Delete Harvest plan" }));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("stays until you approve it");
    await userEvent.click(within(dialog).getByRole("button", { name: "Ask for approval" }));
    await waitFor(() => expect(callsTo("DELETE /api/documents/1")).toHaveLength(1));
    expect(await screen.findByRole("link", { name: "Delete waits for approval #7" })).toHaveAttribute("href", "/approvals");
    expect(screen.getByRole("link", { name: "Open the Approval Center" })).toBeInTheDocument();
  });

  it("formats sizes", () => {
    expect(formatSize(512)).toBe("512 B");
    expect(formatSize(2048)).toBe("2.0 KB");
    expect(formatSize(5 * 1024 * 1024)).toBe("5.0 MB");
  });
});
