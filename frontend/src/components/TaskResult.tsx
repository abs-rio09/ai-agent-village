// An agent's result on a chat task card (DEV-WORK-01): the text the agent wrote, shown as
// Markdown and folded when long. For a routed request it is the delegated agent's own result
// (not the Central Manager's report around it); the full report stays in the Task Center.

import { ChevronDown, ChevronUp } from "lucide-react";
import { useState, type ReactNode } from "react";

import { type TaskDetail } from "../api";
import Markdown from "./Markdown";

const HELD = ["reminder", "general"];
const FOLD_CHARS = 600;

/** The task whose output is the agent's result: the task itself, or its one finished child. */
export function resultTask(task: TaskDetail): TaskDetail | TaskDetail["children"][number] | null {
  if (HELD.includes(task.kind ?? "") || !["SUCCEEDED", "FAILED"].includes(task.status)) return null;
  const done = task.children.filter((child) => child.output && ["SUCCEEDED", "FAILED"].includes(child.status));
  if (task.kind === "request" && done.length === 1) return done[0] ?? null;
  return task.output ? task : null;
}

/** `childOnly`: only a delegated agent's result (the Task Center shows the task's own output already). */
export function TaskResult({ task, actions, childOnly = false }: { task: TaskDetail; actions?: ReactNode; childOnly?: boolean }) {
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
        {actions}
      </div>
    </div>
  );
}
