import { Download, Trash2, Upload } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router";

import {
  ApiError,
  DOCUMENT_EXTENSIONS,
  MAX_DOCUMENT_BYTES,
  api,
  errorMessage,
  type DocumentEntry,
  type ExtractStatus,
  type OrgTree,
} from "../api";
import { Badge, formatTime } from "../components/agents";
import { Dialog } from "../components/Dialog";
import { EmptyState, PageHeader } from "../components/org";
import { Button, ErrorBanner } from "../components/ui";
import { useLive, type LiveTopic } from "../live";

// Documents (built as DEV-M6-A; M10 Part A under v2, D-V2-01): upload, list, download, ask to
// delete. Only enough to prove that storage and text extraction work — the full Document Manager
// (search, notes, summaries, viewer) comes in M10. Files stay on this PC; their text is read by the village's own worker.

// "approvals": a rejected or cancelled delete request changes what a row shows.
const DOCUMENT_TOPICS: LiveTopic[] = ["documents", "approvals"];

const STATUS: Record<ExtractStatus, { tone: "good" | "warn" | "bad" | "muted"; label: string }> = {
  pending: { tone: "warn", label: "reading text…" },
  ok: { tone: "good", label: "text ok" },
  empty: { tone: "muted", label: "no text" },
  failed: { tone: "bad", label: "failed" },
};

export function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

interface OfficeChoice {
  id: number;
  label: string;
  upazilaId: number | null;
}

function officeChoices(tree: OrgTree | null, upazilaId: number | ""): OfficeChoice[] {
  if (!tree) return [];
  const choices: OfficeChoice[] = [];
  for (const upazila of tree.upazilas) {
    if (upazilaId !== "" && upazila.id !== upazilaId) continue;
    for (const union of upazila.unions) {
      for (const ward of union.wards) {
        if (ward.office) choices.push({ id: ward.office.id, label: `${upazila.name} › ${union.name} › ${ward.office.name}`, upazilaId: upazila.id });
      }
    }
  }
  if (upazilaId === "" && tree.central_office) {
    choices.unshift({ id: tree.central_office.id, label: tree.central_office.name, upazilaId: null });
  }
  return choices;
}

type UploadState = { kind: "idle" } | { kind: "busy"; name: string } | { kind: "done"; doc: DocumentEntry } | { kind: "error"; message: string };

function UploadForm({ tree, onUploaded }: { tree: OrgTree | null; onUploaded: (doc: DocumentEntry) => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [upazilaId, setUpazilaId] = useState<number | "">("");
  const [officeId, setOfficeId] = useState<number | "">("");
  const [state, setState] = useState<UploadState>({ kind: "idle" });
  const input = useRef<HTMLInputElement>(null);
  const offices = useMemo(() => officeChoices(tree, upazilaId), [tree, upazilaId]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!file) {
      setState({ kind: "error", message: "Choose a file first." });
      return;
    }
    const lower = file.name.toLowerCase();
    if (!DOCUMENT_EXTENSIONS.some((ext) => lower.endsWith(ext))) {
      setState({ kind: "error", message: `Only ${DOCUMENT_EXTENSIONS.join(", ")} files can be uploaded.` });
      return;
    }
    if (file.size > MAX_DOCUMENT_BYTES) {
      setState({ kind: "error", message: `“${file.name}” is too large: the limit is ${MAX_DOCUMENT_BYTES / (1024 * 1024)} MB per file.` });
      return;
    }
    setState({ kind: "busy", name: file.name });
    try {
      const doc = await api.uploadDocument({
        file,
        title,
        upazila_id: upazilaId === "" ? null : upazilaId,
        office_id: officeId === "" ? null : officeId,
      });
      setState({ kind: "done", doc });
      setFile(null);
      setTitle("");
      if (input.current) input.current.value = "";
      onUploaded(doc);
    } catch (cause) {
      const message = cause instanceof ApiError && cause.status === 409 ? `${cause.message} Nothing new was stored.` : errorMessage(cause, "The upload failed.");
      setState({ kind: "error", message });
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="panel space-y-4 p-5" aria-label="Upload a document">
      <div className="grid gap-4 md:grid-cols-2">
        <div>
          <label htmlFor="doc-file" className="mb-1.5 block text-sm font-medium text-mist-100">
            File
          </label>
          <input
            ref={input}
            id="doc-file"
            type="file"
            accept={DOCUMENT_EXTENSIONS.join(",")}
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            className="block w-full text-sm text-mist-300 file:mr-3 file:rounded-lg file:border-0 file:bg-night-700 file:px-3 file:py-2 file:text-mist-100"
          />
          <p className="mt-1 text-xs text-mist-400">PDF, Word (.docx), text or Markdown, up to {MAX_DOCUMENT_BYTES / (1024 * 1024)} MB. Stored on this PC only.</p>
        </div>
        <div>
          <label htmlFor="doc-title" className="mb-1.5 block text-sm font-medium text-mist-100">
            Title (optional)
          </label>
          <input id="doc-title" value={title} maxLength={200} onChange={(event) => setTitle(event.target.value)} className="input w-full" placeholder="The file name is used if empty" />
        </div>
        <div>
          <label htmlFor="doc-upazila" className="mb-1.5 block text-sm font-medium text-mist-100">
            Upazila (optional)
          </label>
          <select
            id="doc-upazila"
            className="input w-full"
            value={upazilaId}
            onChange={(event) => {
              setUpazilaId(event.target.value === "" ? "" : Number(event.target.value));
              setOfficeId("");
            }}
          >
            <option value="">— none —</option>
            {tree?.upazilas.map((upazila) => (
              <option key={upazila.id} value={upazila.id}>
                {upazila.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="doc-office" className="mb-1.5 block text-sm font-medium text-mist-100">
            Office (optional)
          </label>
          <select id="doc-office" className="input w-full" value={officeId} onChange={(event) => setOfficeId(event.target.value === "" ? "" : Number(event.target.value))}>
            <option value="">— none —</option>
            {offices.map((office) => (
              <option key={office.id} value={office.id}>
                {office.label}
              </option>
            ))}
          </select>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-4">
        <Button type="submit" icon={<Upload size={16} aria-hidden="true" />} busy={state.kind === "busy"}>
          Upload
        </Button>
        <p role="status" className="text-sm text-mist-300" data-testid="upload-status">
          {state.kind === "busy" && `Uploading “${state.name}”…`}
          {state.kind === "done" && `Uploaded “${state.doc.title}”. Its text is read in the background.`}
        </p>
      </div>
      {state.kind === "error" && <ErrorBanner>{state.message}</ErrorBanner>}
    </form>
  );
}

function DeleteDialog({ doc, onClose, onRequested }: { doc: DocumentEntry; onClose: () => void; onRequested: () => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      await api.deleteDocument(doc.id);
      await onRequested();
      onClose();
    } catch (cause) {
      setError(errorMessage(cause, "The delete request failed."));
      setBusy(false);
    }
  }
  return (
    <Dialog title="Ask to delete this document?" onClose={onClose}>
      <div className="space-y-4 text-sm text-mist-300">
        <p>
          Deleting a file is a sensitive action. This creates a request in the <strong className="text-mist-50">Approval Center</strong>; “{doc.title}” stays until you approve it there.
        </p>
        {error && <ErrorBanner>{error}</ErrorBanner>}
        <div className="flex justify-end gap-3">
          <Button variant="ghost" onClick={onClose}>
            Keep it
          </Button>
          <Button variant="danger" busy={busy} onClick={() => void confirm()}>
            Ask for approval
          </Button>
        </div>
      </div>
    </Dialog>
  );
}

function place(doc: DocumentEntry): string {
  if (doc.upazila && doc.office) return `${doc.upazila.name} › ${doc.office.name}`;
  return doc.office?.name ?? doc.upazila?.name ?? "—";
}

export default function DocumentsPage({ timezone }: { timezone?: string }) {
  const [docs, setDocs] = useState<DocumentEntry[] | null>(null);
  const [tree, setTree] = useState<OrgTree | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<DocumentEntry | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      setDocs(await api.documents());
      setError(null);
    } catch (cause) {
      setError(errorMessage(cause, "Could not load the documents."));
    }
  }, []);

  useLive(DOCUMENT_TOPICS, reload);

  useEffect(() => {
    void reload();
    void api.orgTree().then(setTree, () => setTree(null));
  }, [reload]);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Knowledge"
        title="Documents"
        intro="Upload PDF, Word, text and Markdown files. They stay on this PC; the village reads their text in the background. Search, notes and summaries come in M10."
      />
      <UploadForm tree={tree} onUploaded={() => void reload()} />
      {notice && (
        <p role="status" className="panel px-4 py-3 text-sm text-mist-200">
          {notice} <Link to="/approvals" className="text-lantern-300 underline-offset-4 hover:underline">Open the Approval Center</Link>
        </p>
      )}
      {error && <ErrorBanner>{error}</ErrorBanner>}
      {docs !== null && docs.length === 0 && <EmptyState title="No documents yet">Upload a file above to add the first one.</EmptyState>}
      {docs !== null && docs.length > 0 && (
        <section className="panel overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="text-xs uppercase tracking-wider text-mist-400">
              <tr>
                <th className="px-4 py-3 font-medium">Title</th>
                <th className="px-4 py-3 font-medium">Type</th>
                <th className="px-4 py-3 font-medium">Size</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Upazila / Office</th>
                <th className="px-4 py-3 font-medium">Uploaded</th>
                <th className="px-4 py-3 font-medium">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {docs.map((doc) => (
                <tr key={doc.id} className="border-t border-night-700" aria-label={`Document ${doc.title}`}>
                  <td className="px-4 py-3">
                    <p className="font-medium text-mist-50">{doc.title}</p>
                    <p className="text-xs text-mist-400">{doc.original_filename}</p>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs uppercase text-mist-300">{doc.ext}</td>
                  <td className="px-4 py-3 text-mist-300">{formatSize(doc.size_bytes)}</td>
                  <td className="px-4 py-3" title={doc.extract_error ?? undefined}>
                    <Badge tone={STATUS[doc.extract_status].tone} testId="extract-status">
                      {STATUS[doc.extract_status].label}
                    </Badge>
                    {doc.extract_error && <p className="mt-1 max-w-56 text-xs text-mist-400">{doc.extract_error}</p>}
                  </td>
                  <td className="px-4 py-3 text-mist-300">{place(doc)}</td>
                  <td className="px-4 py-3 text-xs text-mist-400">{formatTime(doc.created_at, timezone)}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-end gap-2">
                      <a
                        href={api.documentDownloadUrl(doc.id)}
                        download
                        className="inline-flex items-center gap-1.5 rounded-lg border border-night-600 px-2.5 py-1.5 text-xs font-semibold text-mist-100 hover:bg-night-800"
                        aria-label={`Download ${doc.title}`}
                      >
                        <Download size={14} aria-hidden="true" /> Download
                      </a>
                      {doc.delete_approval_id !== null ? (
                        <Link to="/approvals" className="text-xs text-lantern-300 underline-offset-4 hover:underline">
                          Delete waits for approval #{doc.delete_approval_id}
                        </Link>
                      ) : (
                        <Button size="sm" variant="danger" icon={<Trash2 size={14} aria-hidden="true" />} onClick={() => setDeleting(doc)} aria-label={`Delete ${doc.title}`}>
                          Delete
                        </Button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      {deleting && (
        <DeleteDialog
          doc={deleting}
          onClose={() => setDeleting(null)}
          onRequested={async () => {
            setNotice(`Delete of “${deleting.title}” requested. The file stays until you approve it.`);
            await reload();
          }}
        />
      )}
    </div>
  );
}
