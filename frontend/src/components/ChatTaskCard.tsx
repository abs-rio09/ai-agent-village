// The task a chat message created (M6 Chat C): title, agent, live status, a link to the Task
// Center, and — when the task waits for the Chairman — Approve / Reject through the normal
// approvals API (the same permission checks as the Approval Center; nothing is bypassed).

import { ExternalLink, RotateCcw, ShieldCheck } from "lucide-react";
import { useCallback, useState } from "react";
import { Link } from "react-router";

import { api, errorMessage, isHeldOpen, type Approval, type TaskDetail } from "../api";
import { useLive } from "../live";
import { TaskStatusBadge, formatTime, isActiveStatus } from "./agents";
import { TaskResult, canRetry, failureReason, retryLinks } from "./TaskResult";
import { Button } from "./ui";

/** Who works on the task: the agent(s) the Central Manager delegated to, else its own agent. */
function workers(task: TaskDetail): string {
  const delegated = task.children.map((child) => child.assigned_agent?.display_name).filter(Boolean) as string[];
  if (delegated.length) return [...new Set(delegated)].join(", ");
  if (task.assigned_agent && !task.assigned_agent.is_central_manager) return task.assigned_agent.display_name;
  if (task.assigned_agent) return `${task.assigned_agent.display_name} (routing)`;
  return "not assigned yet";
}

export function ChatTaskCard({ taskId }: { taskId: number }) {
  const [task, setTask] = useState<TaskDetail | null>(null);
  const [approval, setApproval] = useState<Approval | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [gone, setGone] = useState(false);
  const [deciding, setDeciding] = useState<"approve" | "reject" | null>(null);
  const [acting, setActing] = useState<"done" | "snooze" | "cancel" | "retry" | null>(null);

  const load = useCallback(async () => {
    try {
      const fresh = await api.task(taskId);
      setTask(fresh);
      setGone(false);
      setApproval(fresh.pending_approval_id != null ? await api.approval(fresh.pending_approval_id) : null);
    } catch (cause) {
      if ((cause as { status?: number }).status === 404) setGone(true);
      else setError(errorMessage(cause));
    }
  }, [taskId]);
  useLive(["tasks", "approvals"], load, taskId);

  async function decide(decision: "approve" | "reject") {
    if (!approval) return;
    setDeciding(decision);
    setError(null);
    try {
      await api.decideApproval(approval.id, decision, "");
      await load();
    } catch (cause) {
      setError(errorMessage(cause));
      await load();
    } finally {
      setDeciding(null);
    }
  }

  async function act(action: "done" | "snooze" | "cancel") {
    setActing(action);
    setError(null);
    try {
      await (action === "done" ? api.markTaskDone(taskId) : action === "snooze" ? api.snoozeTask(taskId, 10) : api.cancelTask(taskId));
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      await load();
      setActing(null);
    }
  }

  async function retry() {
    setActing("retry");
    setError(null);
    try {
      await api.retryTask(taskId); // the new attempt gets its own card in the chat (posted by the server)
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      await load();
      setActing(null);
    }
  }

  if (gone) {
    return <p data-testid="chat-task-card" className="mt-2 text-xs text-mist-500">Task #{taskId} is no longer in the village.</p>;
  }
  return (
    <div data-testid="chat-task-card" className="mt-2 rounded-xl border border-night-600 bg-night-850 p-3 text-sm">
      {task === null ? (
        <p className="text-xs text-mist-500">{error ?? `Loading task #${taskId}…`}</p>
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-[11px] text-mist-500">#{task.id}</span>
            <span className="min-w-0 flex-1 truncate font-medium text-mist-50">{task.title}</span>
            <TaskStatusBadge status={task.status} />
          </div>
          <p className="mt-1 text-xs text-mist-400">
            Agent: <span data-testid="chat-task-agent" className="text-mist-200">{workers(task)}</span>
          </p>
          {task.due_at && (
            <p data-testid="chat-task-due" className="mt-0.5 text-xs text-mist-400">
              Due: <span className="text-mist-200">{formatTime(task.due_at)}</span>
            </p>
          )}
          {isActiveStatus(task.status) && (
            <div className="mt-2 flex flex-wrap gap-2">
              {isHeldOpen(task) && (
                <Button size="sm" busy={acting === "done"} disabled={acting !== null} onClick={() => void act("done")}>
                  Done
                </Button>
              )}
              {isHeldOpen(task) && task.kind === "reminder" && task.reminded_at && (
                <Button size="sm" variant="ghost" busy={acting === "snooze"} disabled={acting !== null} onClick={() => void act("snooze")}>
                  Snooze 10 min
                </Button>
              )}
              <Button size="sm" variant="ghost" busy={acting === "cancel"} disabled={acting !== null} onClick={() => void act("cancel")}>
                Cancel
              </Button>
            </div>
          )}
          {task.status === "FAILED" && (
            <div className="mt-1.5 flex flex-wrap items-center gap-2">
              <p data-testid="failure-reason" className="min-w-0 flex-1 text-xs text-clay-300">
                {failureReason(task)}
              </p>
              {canRetry(task) && (
                <Button size="sm" busy={acting === "retry"} disabled={acting !== null} icon={<RotateCcw size={13} aria-hidden="true" />} onClick={() => void retry()}>
                  Retry
                </Button>
              )}
              {retryLinks(task).retriedAs !== null && (
                <Link to={`/tasks?id=${retryLinks(task).retriedAs}`} className="text-xs text-river-300 hover:underline">
                  Retried as #{retryLinks(task).retriedAs}
                </Link>
              )}
            </div>
          )}
          {retryLinks(task).retryOf !== null && <p className="mt-0.5 text-[11px] text-mist-500">Retry of task #{retryLinks(task).retryOf}</p>}
          <TaskResult task={task} />
          {approval && approval.status === "PENDING" && (
            <div data-testid="chat-approval" className="mt-2 rounded-lg border border-lantern-400/40 bg-lantern-400/5 p-2.5">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-lantern-300">
                <ShieldCheck size={13} aria-hidden="true" /> Waiting for your approval
              </p>
              <p className="mt-1 text-xs text-mist-200">
                {approval.agent?.display_name ?? "You"} asks: {approval.action}
              </p>
              {approval.risk_info && <p className="mt-0.5 text-[11px] text-mist-400">Risk: {approval.risk_info}</p>}
              <div className="mt-2 flex gap-2">
                <Button size="sm" busy={deciding === "approve"} disabled={deciding !== null} onClick={() => void decide("approve")}>
                  Approve
                </Button>
                <Button size="sm" variant="danger" busy={deciding === "reject"} disabled={deciding !== null} onClick={() => void decide("reject")}>
                  Reject
                </Button>
              </div>
            </div>
          )}
          {error && <p role="alert" className="mt-1 text-xs text-clay-300">{error}</p>}
          <Link to={`/tasks?id=${task.id}`} className="mt-2 inline-flex items-center gap-1 text-xs text-river-300 hover:underline">
            Open in Task Center <ExternalLink size={11} aria-hidden="true" />
          </Link>
        </>
      )}
    </div>
  );
}
