// An agent's result on a chat task card (DEV-WORK-01): the text the agent wrote, shown as
// Markdown and folded when long. For a routed request it is the delegated agent's own result
// (not the Central Manager's report around it); the full report stays in the Task Center.
//
// DEV-WORK-02: keep it — "Save as note" stores it in memory with a scope the owner picks (the
// normal POST /api/memory, so the scope and customer-data rules apply), "Download .md" saves it as
// a Markdown file (made in the browser; nothing new on the server).

import { ChevronDown, ChevronUp, Download, NotebookPen } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { api, errorMessage, type AgentLocation, type MemoryScope, type Task, type TaskDetail } from "../api";
import Markdown from "./Markdown";
import { Thumbs } from "./Thumbs";
import { Button } from "./ui";

const HELD = ["reminder", "general"];
const SYSTEM_KINDS = ["health_check", "daily_report"];
const FOLD_CHARS = 600;
const NOTE_MAX = 4000; // the memory content limit (app/memory.py CONTENT_MAX)
const TITLE_MAX = 120;

/** The task whose output is the agent's result: the task itself, or its one finished child. */
export function resultTask(task: TaskDetail): TaskDetail | Task | null {
  if (HELD.includes(task.kind ?? "") || !["SUCCEEDED", "FAILED"].includes(task.status)) return null;
  const done = task.children.filter((child) => child.output && ["SUCCEEDED", "FAILED"].includes(child.status));
  if (task.kind === "request" && done.length === 1) return done[0] ?? null;
  return task.output ? task : null;
}

const REASON_MAX = 180;

/** DEV-WORK-04: why a task failed, in one line. For a request whose delegated task failed, the
 * delegated task's own reason (not "None of the delegated tasks succeeded: …"). */
export function failureReason(task: TaskDetail): string | null {
  if (task.status !== "FAILED") return null;
  const child = task.children.find((item) => item.status === "FAILED" && item.error);
  const raw = (task.error?.startsWith("None of the delegated tasks succeeded") && child?.error) || task.error || "No reason was recorded.";
  const line = raw.split("\n")[0]!.replace(/\s+/g, " ").trim();
  return line.length > REASON_MAX ? `${line.slice(0, REASON_MAX - 1).trimEnd()}…` : line;
}

/** The task this one was retried as / is a retry of (input.retried_as / input.retry_of). */
export function retryLinks(task: Task): { retriedAs: number | null; retryOf: number | null } {
  const value = (key: string) => (typeof task.input?.[key] === "number" ? (task.input[key] as number) : null);
  return { retriedAs: value("retried_as"), retryOf: value("retry_of") };
}

export function canRetry(task: Task): boolean {
  return task.status === "FAILED" && task.parent_task_id === null && ["request", "direct", "scheduled"].includes(task.kind ?? "request") && retryLinks(task).retriedAs === null;
}

/** True when a task's own output is a finished result worth keeping (not a held or system task). */
export function isKeepable(task: Task): boolean {
  return task.status === "SUCCEEDED" && Boolean(task.output) && !HELD.includes(task.kind ?? "") && !SYSTEM_KINDS.includes(task.kind ?? "");
}

/** The note text: the result without the system's closing "DONE" line, plus where it came from. */
export function noteContent(task: Task, title: string): string {
  const output = (task.output ?? "").replace(/\n+---\n\*\*DONE\*\*[^\n]*\s*$/, "").trim();
  const source = `\n\n(From task #${task.id}${task.assigned_agent ? `, ${task.assigned_agent.display_name}` : ""}: ${title})`;
  const room = NOTE_MAX - source.length;
  const body = output.length > room ? `${output.slice(0, room - 40).trimEnd()}\n… (cut; the full result is in the task)` : output;
  return body + source;
}

/** The Markdown file: a heading, where it came from, the whole result. */
export function markdownFile(task: Task, title: string): { name: string; text: string } {
  const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 50) || "result";
  const who = task.assigned_agent ? ` · ${task.assigned_agent.display_name}` : "";
  const when = task.completed_at ? ` · ${task.completed_at.slice(0, 16).replace("T", " ")} UTC` : "";
  return { name: `task-${task.id}-${slug}.md`, text: `# ${title}\n\nTask #${task.id}${who}${when}\n\n${task.output ?? ""}\n` };
}

function download(name: string, text: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

interface Choice {
  key: string;
  label: string;
  scope: MemoryScope;
  upazila_id?: number;
  agent_id?: number;
}

function SaveAsNote({ task, title }: { task: Task; title: string }) {
  const agent = task.assigned_agent && !task.assigned_agent.is_central_manager ? task.assigned_agent : null;
  const [open, setOpen] = useState(false);
  const [location, setLocation] = useState<AgentLocation | null>(null);
  const [choice, setChoice] = useState(agent ? "agent" : "village");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);

  async function start() {
    setOpen(true);
    setError(null);
    if (agent && location === null) {
      try {
        setLocation((await api.agent(agent.id)).location);
      } catch {
        // without the location only the agent's notes and village memory are offered
      }
    }
  }

  const choices: Choice[] = [
    ...(agent ? [{ key: "agent", label: `${agent.display_name}'s notes (agent memory)`, scope: "AGENT" as const, agent_id: agent.id }] : []),
    ...(location?.upazila ? [{ key: "upazila", label: `${location.upazila.name} memory`, scope: "UPAZILA" as const, upazila_id: location.upazila.id }] : []),
    { key: "village", label: "Village memory (every agent may read it)", scope: "VILLAGE" },
  ];

  async function save() {
    const picked = choices.find((item) => item.key === choice) ?? choices[0]!;
    setBusy(true);
    setError(null);
    try {
      await api.createMemory({
        scope: picked.scope,
        upazila_id: picked.upazila_id ?? null,
        agent_id: picked.agent_id ?? null,
        title: title.length > TITLE_MAX ? `${title.slice(0, TITLE_MAX - 1)}…` : title,
        content: noteContent(task, title),
        contains_customer_data: false,
      });
      setSaved(picked.label);
      setOpen(false);
    } catch (cause) {
      setError(errorMessage(cause, "The note could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  if (saved) {
    return (
      <p role="status" className="text-xs text-paddy-300">
        Saved to {saved}.{" "}
        <Link to="/memory" className="text-river-300 hover:underline">
          Open Memory
        </Link>
      </p>
    );
  }
  if (!open) {
    return (
      <Button size="sm" variant="ghost" icon={<NotebookPen size={13} aria-hidden="true" />} onClick={() => void start()}>
        Save as note
      </Button>
    );
  }
  return (
    <div className="flex w-full flex-wrap items-center gap-2" role="group" aria-label="Save as note">
      <label className="text-xs text-mist-300">
        Save to
        <select
          aria-label="Save to"
          value={choice}
          onChange={(event) => setChoice(event.target.value)}
          className="ml-1.5 rounded border border-night-600 bg-night-900 px-1.5 py-1 text-xs text-mist-100"
        >
          {choices.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label}
            </option>
          ))}
        </select>
      </label>
      <Button size="sm" busy={busy} onClick={() => void save()}>
        Save
      </Button>
      <Button size="sm" variant="ghost" disabled={busy} onClick={() => setOpen(false)}>
        Cancel
      </Button>
      {error && (
        <p role="alert" className="w-full text-xs text-clay-300">
          {error}
        </p>
      )}
    </div>
  );
}

/** "Save as note" and "Download .md" for one finished result. `title`: the request's title. */
export function ResultActions({ task, title }: { task: Task; title: string }) {
  const file = markdownFile(task, title);
  return (
    <>
      <SaveAsNote task={task} title={title} />
      <Button size="sm" variant="ghost" icon={<Download size={13} aria-hidden="true" />} onClick={() => download(file.name, file.text)}>
        Download .md
      </Button>
    </>
  );
}

/** `childOnly`: only a delegated agent's result (the Task Center shows the task's own output already). */
export function TaskResult({ task, childOnly = false }: { task: TaskDetail; childOnly?: boolean }) {
  const [open, setOpen] = useState(false);
  const source = resultTask(task);
  if (!source?.output || (childOnly && source === task)) return null;
  const long = source.output.length > FOLD_CHARS;
  return (
    <div data-testid="task-result" className="mt-2 rounded-lg border border-night-700 bg-night-900/60 p-2.5">
      <p className="eyebrow mb-1">Result{source.assigned_agent ? ` from ${source.assigned_agent.display_name}` : ""}</p>
      <div className={`text-sm text-mist-100 ${long && !open ? "max-h-40 overflow-hidden" : ""}`}>
        <Markdown text={source.output} />
      </div>
      <div className="mt-1.5 flex flex-wrap items-center gap-2">
        {long && (
          <button type="button" onClick={() => setOpen(!open)} className="inline-flex items-center gap-1 text-xs text-river-300 hover:underline">
            {open ? <ChevronUp size={12} aria-hidden="true" /> : <ChevronDown size={12} aria-hidden="true" />}
            {open ? "Show less" : "Show all"}
          </button>
        )}
        {isKeepable(source) && <ResultActions task={source} title={task.title} />}
        <span className="ml-auto">
          <Thumbs target="task" targetId={source.id} load />
        </span>
      </div>
    </div>
  );
}
