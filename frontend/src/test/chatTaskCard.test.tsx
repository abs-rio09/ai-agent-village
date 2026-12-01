import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";

import type { TaskDetail } from "../api";
import { ChatTaskCard } from "../components/ChatTaskCard";
import { makeTask, mockFetch } from "./helpers";

function held(extra: Partial<TaskDetail> = {}): TaskDetail {
  return { ...makeTask({ id: 4, title: "remind me to stretch in 1 minute", kind: "reminder", status: "ASSIGNED" }), children: [], messages: [], ...extra };
}

function renderCard() {
  render(
    <MemoryRouter>
      <ChatTaskCard taskId={4} />
    </MemoryRouter>,
  );
  return userEvent.setup();
}

describe("Chat task card — reminders (DEV-TASK-02)", () => {
  it("a fired reminder has Done and Snooze 10 min, and shows its due time", async () => {
    const routes: Parameters<typeof mockFetch>[0] = {
      "GET /api/tasks/4": { body: held({ due_at: "2026-12-01T03:00:00Z", reminded_at: "2026-12-01T03:00:30Z" }) },
      "POST /api/tasks/4/snooze": () => {
        routes["GET /api/tasks/4"] = { body: held({ due_at: "2026-12-01T03:10:30Z", reminded_at: null }) };
        return { body: {} };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderCard();
    expect(await screen.findByTestId("chat-task-due")).toHaveTextContent("Due:");
    await user.click(screen.getByRole("button", { name: "Snooze 10 min" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Snooze 10 min" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/4/snooze")[0]?.json).toEqual({ minutes: 10 });
    expect(screen.getByRole("button", { name: "Done" })).toBeInTheDocument(); // still open
  });

  it("Done marks the reminder done; then no buttons are left", async () => {
    const routes: Parameters<typeof mockFetch>[0] = {
      "GET /api/tasks/4": { body: held() },
      "POST /api/tasks/4/done": () => {
        routes["GET /api/tasks/4"] = { body: held({ status: "SUCCEEDED" }) };
        return { body: {} };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderCard();
    expect(screen.queryByRole("button", { name: "Snooze 10 min" })).not.toBeInTheDocument(); // not fired yet
    await user.click(await screen.findByRole("button", { name: "Done" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Done" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/4/done")).toHaveLength(1);
  });

  it("an agent's task gets no Done button, but can be cancelled (DEV-UX-01)", async () => {
    const running = { ...held(), kind: "request", status: "RUNNING" as const };
    const routes: Parameters<typeof mockFetch>[0] = {
      "GET /api/tasks/4": { body: running },
      "POST /api/tasks/4/cancel": () => {
        routes["GET /api/tasks/4"] = { body: { ...running, status: "CANCELLED" } };
        return { body: {} };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderCard();
    await screen.findByText("remind me to stretch in 1 minute");
    expect(screen.queryByRole("button", { name: "Done" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Cancel" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/4/cancel")).toHaveLength(1);
  });

  it("a finished task has no buttons", async () => {
    mockFetch({ "GET /api/tasks/4": { body: { ...held(), status: "SUCCEEDED" } } });
    renderCard();
    await screen.findByText("remind me to stretch in 1 minute");
    expect(screen.queryAllByRole("button")).toHaveLength(0);
  });
});

describe("Chat task card — agent result (DEV-WORK-01)", () => {
  it("shows the delegated agent's result as Markdown, folded when long", async () => {
    const mina = { id: 7, display_name: "Mina", role: "Study Assistant", is_central_manager: false } as TaskDetail["assigned_agent"];
    const child = makeTask({ id: 5, kind: "delegated", status: "SUCCEEDED", assigned_agent: mina, output: `## Week plan\n\n- Mon: maths\n\n${"x ".repeat(400)}\n\n---\n**DONE** — Mina wrote it.` });
    const parent = { ...held(), kind: "request", status: "SUCCEEDED" as const, output: "Central Manager report", children: [child] };
    mockFetch({ "GET /api/tasks/4": { body: parent } });
    const user = renderCard();
    const result = await screen.findByTestId("task-result");
    expect(result).toHaveTextContent("Result from Mina");
    expect(screen.getByRole("heading", { name: "Week plan" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Show all" }));
    expect(screen.getByRole("button", { name: "Show less" })).toBeInTheDocument();
  });

  it("a held reminder shows no result block", async () => {
    mockFetch({ "GET /api/tasks/4": { body: held({ status: "SUCCEEDED", output: "Personal reminder, kept by the Central Manager" }) } });
    renderCard();
    await screen.findByTestId("chat-task-card");
    await waitFor(() => expect(screen.queryByText(/Loading task/)).not.toBeInTheDocument());
    expect(screen.queryByTestId("task-result")).not.toBeInTheDocument();
  });
});

describe("Chat task card — keep the result (DEV-WORK-02)", () => {
  const mina = { id: 7, display_name: "Mina", role: "Study Assistant", avatar_key: "student", is_central_manager: false };
  function direct(): TaskDetail {
    return {
      ...makeTask({ id: 4, title: "make a week plan", kind: "direct", status: "SUCCEEDED", assigned_agent: mina, output: "## Plan\n- Mon\n\n---\n**DONE** — Mina wrote the result above." }),
      completed_at: "2026-12-01T04:00:00Z",
      children: [],
      messages: [],
    };
  }

  it("Save as note stores the result (without the DONE line) in the chosen scope", async () => {
    const { callsTo } = mockFetch({
      "GET /api/tasks/4": { body: direct() },
      "GET /api/agents/7": { body: { id: 7, location: { office: { id: 2, name: "O", kind: "office" }, ward: null, union: null, upazila: { id: 3, name: "Study Upazila" }, path: "Study Upazila" } } },
      "POST /api/memory": { status: 201, body: { id: 9 } },
    });
    const user = renderCard();
    await user.click(await screen.findByRole("button", { name: "Save as note" }));
    const select = await screen.findByRole("combobox", { name: "Save to" });
    await waitFor(() => expect(screen.getByRole("option", { name: "Study Upazila memory" })).toBeInTheDocument());
    await user.selectOptions(select, "upazila");
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Saved to Study Upazila memory");
    const sent = callsTo("POST /api/memory")[0]?.json as Record<string, unknown>;
    expect(sent).toMatchObject({ scope: "UPAZILA", upazila_id: 3, agent_id: null, title: "make a week plan" });
    expect(sent.content).toContain("## Plan");
    expect(sent.content).not.toContain("**DONE**");
    expect(sent.content).toContain("(From task #4, Mina: make a week plan)");
  });

  it("the default is the agent's own notes, and a refused save shows the reason", async () => {
    const { callsTo } = mockFetch({
      "GET /api/tasks/4": { body: direct() },
      "GET /api/agents/7": { status: 500, body: { detail: "boom" } },
      "POST /api/memory": { status: 422, body: { detail: [{ loc: ["body", "contains_customer_data"], msg: "customer data never goes into village memory" }] } },
    });
    const user = renderCard();
    await user.click(await screen.findByRole("button", { name: "Save as note" }));
    expect(await screen.findByRole("combobox", { name: "Save to" })).toHaveValue("agent");
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(callsTo("POST /api/memory")[0]?.json).toMatchObject({ scope: "AGENT", agent_id: 7 });
  });

  it("Download .md makes a Markdown file of the whole result", async () => {
    mockFetch({ "GET /api/tasks/4": { body: direct() } });
    const blobs: Blob[] = [];
    const create = vi.fn((blob: Blob) => {
      blobs.push(blob);
      return "blob:x";
    });
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: create, revokeObjectURL: vi.fn() }));
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
    const user = renderCard();
    await user.click(await screen.findByRole("button", { name: "Download .md" }));
    expect(click).toHaveBeenCalledTimes(1);
    const text = await blobs[0]!.text();
    expect(text).toMatch(/^# make a week plan\n\nTask #4 · Mina · 2026-12-01 04:00 UTC\n\n## Plan/);
    expect(text).toContain("**DONE**");
    click.mockRestore();
  });
});

describe("Chat task card — failed tasks (DEV-WORK-04)", () => {
  const mina = { id: 7, display_name: "Mina", role: "Study Assistant", avatar_key: "student", is_central_manager: false };

  it("shows the delegated agent's reason in one line and retries the request", async () => {
    const child = makeTask({ id: 5, kind: "delegated", status: "FAILED", parent_task_id: 4, assigned_agent: mina, error: "NOT DONE — Ollama is not running on this PC (nothing answers on 127.0.0.1:11434).\nmore" });
    const failed = { ...held(), kind: "request", status: "FAILED" as const, error: "None of the delegated tasks succeeded: task #5 FAILED (NOT DONE — …)", children: [child] };
    const routes: Parameters<typeof mockFetch>[0] = {
      "GET /api/tasks/4": { body: failed },
      "POST /api/tasks/4/retry": () => {
        routes["GET /api/tasks/4"] = { body: { ...failed, input: { retried_as: 9 } } };
        return { status: 201, body: { ...failed, id: 9, status: "QUEUED" } };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderCard();
    expect(await screen.findByTestId("failure-reason")).toHaveTextContent(/^NOT DONE — Ollama is not running on this PC \(nothing answers on 127\.0\.0\.1:11434\)\.$/);
    await user.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByRole("link", { name: "Retried as #9" })).toHaveAttribute("href", "/tasks?id=9");
    expect(screen.queryByRole("button", { name: "Retry" })).not.toBeInTheDocument(); // once
    expect(callsTo("POST /api/tasks/4/retry")).toHaveLength(1);
  });

  it("a new attempt says which task it retries", async () => {
    mockFetch({ "GET /api/tasks/4": { body: { ...held(), kind: "direct", status: "RUNNING", assigned_agent: mina, input: { retry_of: 3, attempt: 2 } } } });
    renderCard();
    expect(await screen.findByText("Retry of task #3")).toBeInTheDocument();
  });
});
