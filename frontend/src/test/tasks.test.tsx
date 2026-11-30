import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router";
import { describe, expect, it } from "vitest";

import type { TaskDetail } from "../api";
import Tasks from "../pages/Tasks";
import { DONE_TASK, MockEventSource, makeTask, mockFetch } from "./helpers";

function renderTasks(path = "/tasks") {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/tasks" element={<Tasks timezone="Asia/Dhaka" />} />
        <Route path="/agents/profile" element={<p>agent profile</p>} />
      </Routes>
    </MemoryRouter>,
  );
  return userEvent.setup();
}

const LIST = "GET /api/tasks?top_level=true";
const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

describe("Task Center", () => {
  it("sends a request to the Central Manager and shows it in the list", async () => {
    const queued = makeTask({ id: 5, title: "help me prepare for my exam", description: "Physics" });
    const detail: TaskDetail = { ...queued, children: [], messages: [] };
    const routes: Parameters<typeof mockFetch>[0] = {
      [LIST]: { body: [] },
      "POST /api/tasks": { status: 201, body: queued },
      "GET /api/tasks/5": { body: detail },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderTasks();

    expect(await screen.findByText("No requests yet. Send the first one above.")).toBeInTheDocument();
    const form = screen.getByRole("form", { name: "Send to Central Manager" });
    await user.click(within(form).getByRole("button", { name: "Send to Central Manager" }));
    expect(within(form).getByRole("alert")).toHaveTextContent("Write what you need.");
    expect(callsTo("POST /api/tasks")).toHaveLength(0);

    await user.type(within(form).getByLabelText("Request"), "  help me prepare for my exam ");
    await user.type(within(form).getByLabelText("Details (optional)"), "Physics");
    await user.selectOptions(within(form).getByLabelText("Priority"), "High");
    routes[LIST] = { body: [queued] }; // what the server lists after the POST
    await user.click(within(form).getByRole("button", { name: "Send to Central Manager" }));

    await waitFor(() => expect(callsTo("POST /api/tasks")).toHaveLength(1));
    expect(callsTo("POST /api/tasks")[0]!.json).toEqual({ title: "help me prepare for my exam", description: "Physics", priority: "high" });

    const list = screen.getByRole("region", { name: "Tasks" });
    const row = await within(list).findByRole("link", { name: /#5 help me prepare for my exam/ });
    expect(within(row).getByTestId("task-status")).toHaveTextContent("QUEUED");
    await waitFor(() => expect(row).toHaveAttribute("aria-current", "true")); // the new request is opened (after the navigation)
    expect(within(form).getByLabelText("Request")).toHaveValue("");

    const panel = await screen.findByRole("region", { name: "Task 5" });
    expect(within(panel).getByText("Waiting for the Central Manager to route this request…")).toBeInTheDocument();
    expect(within(panel).getByText("not assigned yet")).toBeInTheDocument();
    expect(within(panel).getByRole("button", { name: "Cancel task" })).toBeInTheDocument();
  });

  it("says when an AI picked the agent (DEV-ROUTE-01), not 'not by an AI model'", async () => {
    const message = DONE_TASK.messages[0]!;
    const routing = { ...(message.payload.routing as Record<string, unknown>), matched_keywords: [], method: "picked by AI (Ollama · qwen2.5:1.5b)", active_candidates: 3 };
    const picked: TaskDetail = { ...DONE_TASK, messages: [{ ...message, payload: { ...message.payload, routing } }, ...DONE_TASK.messages.slice(1)] };
    mockFetch({ [LIST]: { body: [picked] }, "GET /api/tasks/1": { body: picked } });
    renderTasks("/tasks?id=1");
    const panel = await screen.findByRole("region", { name: "Task 1" });
    const result = within(panel).getByRole("region", { name: "Routing result" });
    expect(result).toHaveTextContent("No keyword matched; picked by AI (Ollama · qwen2.5:1.5b) among 3 active agents.");
    expect(result).not.toHaveTextContent("not by an AI model");
  });

  it.each([
    ["reminder", "A personal reminder, kept by the Central Manager"],
    ["general", "A general task, kept by the Central Manager"],
  ])("a held %s task says the Central Manager keeps it open", async (kind, words) => {
    const held: TaskDetail = { ...makeTask({ id: 7, title: "remind me to submit NLP lab report tomorrow", kind, status: "ASSIGNED" }), children: [], messages: [] };
    mockFetch({ [LIST]: { body: [held] }, "GET /api/tasks/7": { body: held } });
    renderTasks("/tasks?id=7");
    const panel = await screen.findByRole("region", { name: "Task 7" });
    const result = within(panel).getByRole("region", { name: "Routing result" });
    expect(result).toHaveTextContent(words);
    expect(result).toHaveTextContent("It stays open until you mark it done or cancel it.");
    expect(within(panel).queryByText("Waiting for the Central Manager to route this request…")).not.toBeInTheDocument();
  });

  it("renders the routing result, child tasks, agent messages, output and timestamps of a task", async () => {
    mockFetch({ [LIST]: { body: [DONE_TASK] }, "GET /api/tasks/1": { body: DONE_TASK } });
    renderTasks("/tasks?id=1");

    const panel = await screen.findByRole("region", { name: "Task 1" });
    expect(within(panel).getByRole("heading", { name: "help me prepare for my exam" })).toBeInTheDocument();
    expect(within(panel).getAllByTestId("task-status")[0]).toHaveTextContent("SUCCEEDED");
    expect(within(panel).queryByRole("button", { name: "Cancel task" })).not.toBeInTheDocument(); // finished

    const routing = within(panel).getByRole("region", { name: "Routing result" });
    expect(routing).toHaveTextContent("Routed to Study Upazila (matched keywords: exam) and delegated to Mina (Study Assistant)");
    expect(routing).toHaveTextContent("Study Upazila › Academic Management › Ward 1: Class Routine");
    expect(routing).toHaveTextContent("not by an AI model");
    expect(within(routing).getByRole("link", { name: "Mina" })).toHaveAttribute("href", "/agents/profile?id=2");

    const children = within(panel).getByRole("region", { name: "Child tasks" });
    const child = within(children).getByRole("listitem", { name: "Child task 2" });
    expect(within(child).getByRole("link", { name: "Mina" })).toBeInTheDocument();
    expect(within(child).getByTestId("task-status")).toHaveTextContent("SUCCEEDED");
    expect(within(child).getByText(/^\[Demo\] Mina \(Study Assistant\)/)).toBeInTheDocument();

    const messages = within(panel).getByRole("region", { name: "Agent messages" });
    const items = within(messages).getAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("delegation");
    expect(items[0]).toHaveTextContent("Central Manager → Mina");
    expect(items[0]).toHaveTextContent("Delegated the task (task #2)");
    expect(items[1]).toHaveTextContent("result");
    expect(items[1]).toHaveTextContent("Mina → Central Manager");
    expect(items[1]).toHaveTextContent("Returned its result");

    expect(within(panel).getByText(/^\[Demo\] Central Manager report/)).toBeInTheDocument(); // final output
    expect(within(panel).getByText("Created by")).toBeInTheDocument();
    for (const name of ["Created", "Started", "Completed"]) {
      expect(within(panel).getByText(name).nextElementSibling).toHaveTextContent(/2026/); // real timestamps
    }
    expect(within(panel).queryByRole("alert")).not.toBeInTheDocument(); // no error
  });

  it("shows the error of a failed request", async () => {
    const reason = "The Central Manager could not tell which Upazila this request belongs to.";
    const failed: TaskDetail = { ...makeTask({ id: 3, title: "hello there", status: "FAILED", error: reason }), children: [], messages: [] };
    mockFetch({ [LIST]: { body: [failed] }, "GET /api/tasks/3": { body: failed } });
    renderTasks("/tasks?id=3");

    const panel = await screen.findByRole("region", { name: "Task 3" });
    expect(within(panel).getByRole("alert")).toHaveTextContent(reason);
    expect(within(panel).getByText("The request was not delegated. The reason is shown under “Error”.")).toBeInTheDocument();
    expect(within(panel).getByText("No task has been delegated.")).toBeInTheDocument();
    expect(within(panel).getByText("No messages yet.")).toBeInTheDocument();
  });

  it("follows a running task through the server's hints, with no timer", async () => {
    const running = makeTask({ id: 1, status: "RUNNING" });
    const routes: Parameters<typeof mockFetch>[0] = { [LIST]: { body: [running] } };
    const { callsTo } = mockFetch(routes);
    renderTasks();

    await screen.findByRole("link", { name: /#1 help me prepare/ });
    await waitFor(() => expect(screen.getByTestId("live-state")).toHaveTextContent("updating live…"));
    await pause(150);
    expect(callsTo(LIST)).toHaveLength(1); // a task is running, yet nothing is asked without a hint

    routes[LIST] = { body: [makeTask({ id: 1, status: "SUCCEEDED" })] }; // the worker finished the task
    act(() => MockEventSource.hint("tasks"));
    await waitFor(() => expect(screen.getByTestId("live-state")).toHaveTextContent("up to date"));
    expect(screen.getByTestId("task-status")).toHaveTextContent("SUCCEEDED");
    expect(callsTo(LIST)).toHaveLength(2);

    act(() => MockEventSource.hint("org")); // not a topic of this page
    await pause(50);
    expect(callsTo(LIST)).toHaveLength(2);
    expect(MockEventSource.active).toHaveLength(1);
  });

  it("says so when the stream is down instead of claiming to be live", async () => {
    MockEventSource.autoOpen = false;
    mockFetch({ [LIST]: { body: [makeTask({ id: 1, status: "RUNNING" })] } });
    renderTasks();
    await screen.findByRole("link", { name: /#1 help me prepare/ });
    act(() => MockEventSource.fail());
    expect(screen.getByTestId("live-state")).toHaveTextContent("reconnecting… checking every 30 s");
  });

  it("marks a held reminder done and shows its due time (DEV-TASK-01)", async () => {
    const held: TaskDetail = {
      ...makeTask({ id: 7, title: "remind me to call Rahim tomorrow at 9am", kind: "reminder", status: "ASSIGNED" }),
      due_at: "2026-12-02T03:00:00Z",
      children: [],
      messages: [],
    };
    const done: TaskDetail = { ...held, status: "SUCCEEDED", completed_at: "2026-12-01T10:00:00Z", output: "Marked done by owner." };
    const routes: Parameters<typeof mockFetch>[0] = {
      [LIST]: { body: [held] },
      "GET /api/tasks/7": { body: held },
      "POST /api/tasks/7/done": () => {
        routes[LIST] = { body: [done] };
        routes["GET /api/tasks/7"] = { body: done };
        return { body: done };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderTasks("/tasks?id=7");
    const panel = await screen.findByRole("region", { name: "Task 7" });
    expect(within(panel).getByText("Due")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /#7 remind me/ })).toHaveTextContent("due ");
    await user.click(within(panel).getByRole("button", { name: "Mark done" }));
    await waitFor(() => expect(within(panel).getAllByTestId("task-status")[0]).toHaveTextContent("SUCCEEDED"));
    expect(callsTo("POST /api/tasks/7/done")).toHaveLength(1);
    expect(within(panel).queryByRole("button", { name: "Mark done" })).not.toBeInTheDocument();
  });

  it("offers Mark done only for held tasks, never for an agent's task", async () => {
    const running: TaskDetail = { ...makeTask({ id: 1, status: "RUNNING" }), children: [], messages: [] };
    mockFetch({ [LIST]: { body: [running] }, "GET /api/tasks/1": { body: running } });
    renderTasks("/tasks?id=1");
    const panel = await screen.findByRole("region", { name: "Task 1" });
    expect(within(panel).getByRole("button", { name: "Cancel task" })).toBeInTheDocument();
    expect(within(panel).queryByRole("button", { name: "Mark done" })).not.toBeInTheDocument();
    expect(within(panel).queryByText("Due")).not.toBeInTheDocument();
  });

  it("cancels a running task", async () => {
    const running: TaskDetail = { ...makeTask({ id: 1, status: "RUNNING" }), children: [], messages: [] };
    const cancelled: TaskDetail = { ...running, status: "CANCELLED", completed_at: "2026-11-15T10:00:05Z" };
    const routes: Parameters<typeof mockFetch>[0] = {
      [LIST]: { body: [running] },
      "GET /api/tasks/1": { body: running },
      "POST /api/tasks/1/cancel": () => {
        routes[LIST] = { body: [cancelled] };
        routes["GET /api/tasks/1"] = { body: cancelled };
        return { body: cancelled };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderTasks("/tasks?id=1");

    const panel = await screen.findByRole("region", { name: "Task 1" });
    await user.click(within(panel).getByRole("button", { name: "Cancel task" }));
    await waitFor(() => expect(within(panel).getAllByTestId("task-status")[0]).toHaveTextContent("CANCELLED"));
    expect(callsTo("POST /api/tasks/1/cancel")).toHaveLength(1);
    expect(within(panel).queryByRole("button", { name: "Cancel task" })).not.toBeInTheDocument();
    expect(within(panel).getByText("The request was cancelled before it was delegated.")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByTestId("live-state")).toHaveTextContent("up to date"));
  });
});
