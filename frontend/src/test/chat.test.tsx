import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router";
import { describe, expect, it } from "vitest";

import type { ChatMessage, Conversation, TaskDetail } from "../api";
import App from "../App";
import { SessionProvider } from "../session";
import { AI_DEMO, HEALTH, MockEventSource, STATS, USER, VILLAGE, makeApproval, makeTask, mockFetch, sseResponse } from "./helpers";

function Where() {
  const location = useLocation();
  return <output data-testid="where">{location.pathname + location.search}</output>;
}

function renderApp(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <SessionProvider>
        <App />
        <Where />
      </SessionProvider>
    </MemoryRouter>,
  );
  return userEvent.setup();
}

const BASE = {
  "GET /api/setup/status": { body: { setup_completed: true } },
  "GET /api/auth/me": { body: USER },
  "GET /api/village": { body: VILLAGE },
  "GET /api/health": { body: HEALTH },
  "GET /api/approvals/pending-count": { body: { pending: 0 } },
  "GET /api/stats/overview": { body: STATS },
  "GET /api/ai/settings": { body: AI_DEMO },
};

function conversation(id: number, title: string): Conversation {
  return { id, title, created_at: "2026-11-29T01:00:00Z", updated_at: "2026-11-29T01:00:00Z" };
}

function message(id: number, role: ChatMessage["role"], content: string, extra: Partial<ChatMessage> = {}): ChatMessage {
  return {
    id,
    conversation_id: 1,
    role,
    content,
    provider: role === "assistant" ? "demo" : null,
    agent_id: null,
    task_id: null,
    created_at: "2026-11-29T01:00:00Z",
    ...extra,
  };
}

describe("chat home", () => {
  it("is the home page, with a live status strip and Chat marked in the sidebar", async () => {
    let stats = { ...STATS, running_tasks: 2, pending_approvals: 1 };
    mockFetch({ ...BASE, "GET /api/stats/overview": () => ({ body: stats }), "GET /api/chat/conversations": { body: [] } });
    renderApp("/");

    expect(await screen.findByRole("textbox", { name: "Message" })).toBeInTheDocument();
    await waitFor(() => expect(screen.getByTestId("strip-running")).toHaveTextContent("2")); // "—" until loaded
    expect(screen.getByTestId("strip-approvals")).toHaveTextContent("1");
    const nav = screen.getByRole("navigation", { name: "Village pages" });
    expect(within(nav).getByRole("link", { name: "Chat" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByText(/Demo mode: fixed rules, not an AI model/)).toBeInTheDocument();

    stats = { ...stats, running_tasks: 0, pending_approvals: 3 };
    act(() => MockEventSource.hint("approvals"));
    await waitFor(() => expect(screen.getByTestId("strip-approvals")).toHaveTextContent("3"));
    expect(screen.getByTestId("strip-running")).toHaveTextContent("0");
  });

  it("keeps the old pages working and sends the old /chat placeholder to the Chat home", async () => {
    mockFetch({ ...BASE, "GET /api/chat/conversations": { body: [] }, "GET /api/activity/recent?limit=20": { body: [] } });
    renderApp("/chat");
    expect(await screen.findByRole("textbox", { name: "Message" })).toBeInTheDocument();
    expect(screen.getByTestId("where")).toHaveTextContent(/^\/$/);
  });

  it("opens a conversation from the list and shows the Demo badge on answers", async () => {
    mockFetch({
      ...BASE,
      "GET /api/chat/conversations": { body: [conversation(1, "Exam plan"), conversation(2, "Shop")] },
      "GET /api/chat/conversations/1/messages": {
        body: [message(1, "user", "help"), message(2, "assistant", "**Village Assistant — Demo mode.**")],
      },
    });
    const user = renderApp("/");
    const list = await screen.findByRole("list", { name: "Chats" });
    await user.click(within(list).getByRole("button", { name: "Exam plan" }));

    expect(screen.getByTestId("where")).toHaveTextContent("/?c=1");
    const answer = await screen.findByTestId("assistant-message");
    expect(within(answer).getByTestId("provider-badge")).toHaveTextContent("Demo");
    expect(within(answer).getByText("Village Assistant — Demo mode.").tagName).toBe("STRONG");
    expect(screen.getByTestId("user-message")).toHaveTextContent("help");
    expect(within(screen.getByTestId("user-message")).queryByTestId("provider-badge")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "Exam plan" })).toBeInTheDocument();
  });

  it("renames, deletes and searches conversations", async () => {
    let conversations = [conversation(1, "Exam plan"), conversation(2, "Shop")];
    const { callsTo } = mockFetch({
      ...BASE,
      "GET /api/chat/conversations": () => ({ body: conversations }),
      "PATCH /api/chat/conversations/1": (init) => {
        const title = (JSON.parse(String(init?.body)) as { title: string }).title;
        conversations = conversations.map((c) => (c.id === 1 ? { ...c, title } : c));
        return { body: conversations[0] };
      },
      "DELETE /api/chat/conversations/2": () => {
        conversations = conversations.filter((c) => c.id !== 2);
        return { status: 204, body: null };
      },
      "GET /api/chat/search?q=cotton": {
        body: [{ conversation_id: 2, title: "Shop", message_id: 9, snippet: "100% cotton shirts", created_at: "2026-11-29T01:00:00Z" }],
      },
      "GET /api/chat/conversations/2/messages": { body: [] },
    });
    const user = renderApp("/");
    const list = await screen.findByRole("list", { name: "Chats" });

    await user.click(within(list).getByRole("button", { name: "Rename Exam plan" }));
    const input = screen.getByRole("textbox", { name: "New name" });
    await user.clear(input);
    await user.type(input, "Physics exam{Enter}");
    await waitFor(() => expect(callsTo("PATCH /api/chat/conversations/1")).toHaveLength(1));
    expect(callsTo("PATCH /api/chat/conversations/1")[0]!.json).toEqual({ title: "Physics exam" });
    expect(await within(list).findByRole("button", { name: "Physics exam" })).toBeInTheDocument();

    await user.click(within(list).getByRole("button", { name: "Delete Shop" }));
    const dialog = screen.getByRole("dialog", { name: "Delete this chat?" });
    expect(dialog).toHaveTextContent("Tasks it created stay in the Task Center");
    await user.click(within(dialog).getByRole("button", { name: "Delete" }));
    await waitFor(() => expect(callsTo("DELETE /api/chat/conversations/2")).toHaveLength(1));
    await waitFor(() => expect(within(list).queryByRole("button", { name: "Shop" })).not.toBeInTheDocument());

    await user.type(screen.getByRole("searchbox", { name: "Search chats" }), "cotton");
    const results = await screen.findByRole("list", { name: "Search results" });
    expect(results).toHaveTextContent("100% cotton shirts");
    await user.click(within(results).getByRole("button", { name: /Shop/ }));
    expect(screen.getByTestId("where")).toHaveTextContent("/?c=2");
  });

  it("streams an answer piece by piece, then shows the saved messages", async () => {
    let saved: ChatMessage[] = [];
    let stream: ReturnType<typeof sseResponse> | null = null;
    const { callsTo } = mockFetch({
      ...BASE,
      "GET /api/chat/conversations": () => ({ body: saved.length ? [conversation(1, "help")] : [] }),
      "POST /api/chat/conversations": { status: 201, body: conversation(1, "New chat") },
      "POST /api/chat/conversations/1/messages": (init) => {
        stream = sseResponse(init?.signal);
        return { body: null, raw: stream.response };
      },
      "GET /api/chat/conversations/1/messages": () => ({ body: saved }),
    });
    const user = renderApp("/");
    const box = await screen.findByRole("textbox", { name: "Message" });
    await user.type(box, "help{Enter}");

    await waitFor(() => expect(stream).not.toBeNull());
    expect(callsTo("POST /api/chat/conversations/1/messages")[0]!.json).toEqual({ content: "help" });
    expect(screen.getByTestId("user-message")).toHaveTextContent("help");
    expect(screen.getByRole("button", { name: "Stop" })).toBeInTheDocument();
    expect(screen.getByText("writing…")).toBeInTheDocument();

    act(() => stream!.send("token", { text: "**Village " }));
    act(() => stream!.send("token", { text: "Assistant**" }));
    // wait for the bold text itself: the message header always says "Village Assistant" too
    await waitFor(() => expect(screen.getByTestId("assistant-message").querySelector("strong")).toHaveTextContent("Village Assistant"));

    saved = [message(1, "user", "help"), message(2, "assistant", "**Village Assistant**")];
    act(() => {
      stream!.send("done", { message_id: 2, user_message_id: 1, provider: "demo", task_id: null });
      stream!.close();
    });
    await waitFor(() => expect(screen.queryByText("writing…")).not.toBeInTheDocument());
    expect(screen.getAllByTestId("assistant-message")).toHaveLength(1);
    expect(screen.getAllByTestId("user-message")).toHaveLength(1);
    expect(within(screen.getByTestId("assistant-message")).getByTestId("provider-badge")).toHaveTextContent("Demo");
    expect(screen.getByRole("button", { name: "Send" })).toBeInTheDocument();
    expect(screen.getByTestId("where")).toHaveTextContent("/?c=1");
  });

  it("Stop ends the stream and says the shown part is kept", async () => {
    let stream: ReturnType<typeof sseResponse> | null = null;
    mockFetch({
      ...BASE,
      "GET /api/chat/conversations": { body: [conversation(1, "Exam")] },
      "GET /api/chat/conversations/1/messages": { body: [] },
      "POST /api/chat/conversations/1/messages": (init) => {
        stream = sseResponse(init?.signal);
        return { body: null, raw: stream.response };
      },
    });
    const user = renderApp("/?c=1");
    await user.type(await screen.findByRole("textbox", { name: "Message" }), "help{Enter}");
    await waitFor(() => expect(stream).not.toBeNull());
    act(() => stream!.send("token", { text: "Part of it" }));
    await waitFor(() => expect(screen.getByTestId("assistant-message")).toHaveTextContent("Part of it"));

    await user.click(screen.getByRole("button", { name: "Stop" }));
    expect(await screen.findByTestId("chat-notice")).toHaveTextContent("Stopped. The part shown so far is kept in this chat.");
    expect(screen.getByRole("button", { name: "Send" })).toBeInTheDocument();
  });

  it("shows the server's error event instead of an answer", async () => {
    let stream: ReturnType<typeof sseResponse> | null = null;
    mockFetch({
      ...BASE,
      "GET /api/chat/conversations": { body: [conversation(1, "Exam")] },
      "GET /api/chat/conversations/1/messages": { body: [message(1, "user", "help")] },
      "POST /api/chat/conversations/1/messages": (init) => {
        stream = sseResponse(init?.signal);
        return { body: null, raw: stream.response };
      },
    });
    const user = renderApp("/?c=1");
    await user.type(await screen.findByRole("textbox", { name: "Message" }), "help{Enter}");
    await waitFor(() => expect(stream).not.toBeNull());
    act(() => {
      stream!.send("error", { detail: "The assistant could not answer. Your message was saved." });
      stream!.close();
    });
    expect(await screen.findByTestId("chat-notice")).toHaveTextContent("The assistant could not answer.");
    expect(screen.queryByTestId("assistant-message")).not.toBeInTheDocument();
  });

  it("shows a script tag in a message as text", async () => {
    mockFetch({
      ...BASE,
      "GET /api/chat/conversations": { body: [conversation(1, "x")] },
      "GET /api/chat/conversations/1/messages": {
        body: [message(1, "user", "<script>alert(1)</script>"), message(2, "assistant", "You said `<script>` <img src=x onerror=alert(1)>")],
      },
    });
    renderApp("/?c=1");
    expect(await screen.findByTestId("user-message")).toHaveTextContent("<script>alert(1)</script>");
    expect(screen.getByTestId("assistant-message")).toHaveTextContent("You said <script> <img src=x onerror=alert(1)>");
    expect(document.querySelector("main script, main img")).toBeNull();
  });

  it("works at phone width: the chat list opens from a button", async () => {
    window.matchMedia = ((query: string) => ({
      matches: /max-width:\s*768px/.test(query),
      media: query,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    })) as unknown as typeof window.matchMedia;
    mockFetch({ ...BASE, "GET /api/chat/conversations": { body: [conversation(1, "Exam plan")] }, "GET /api/chat/conversations/1/messages": { body: [] } });
    const user = renderApp("/");
    expect(await screen.findByRole("textbox", { name: "Message" })).toBeInTheDocument();
    expect(screen.queryByRole("list", { name: "Chats" })).not.toBeInTheDocument();
    expect(within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Chat" })).toHaveAttribute("aria-current", "page");
    await user.click(screen.getByRole("button", { name: "Show chats" }));
    await user.click(within(await screen.findByRole("list", { name: "Chats" })).getByRole("button", { name: "Exam plan" }));
    expect(screen.getByTestId("where")).toHaveTextContent("/?c=1");
    expect(screen.queryByRole("list", { name: "Chats" })).not.toBeInTheDocument(); // closed after choosing
  });
});

// ---------------------------------------------------------------- M6 Chat C: task cards and approvals

const SUMI_REF = { id: 3, display_name: "Sumi", role: "Customer Support Agent", avatar_key: "support", template_key: "customer_support", is_central_manager: false };

function detail(overrides: Partial<TaskDetail> = {}): TaskDetail {
  return { ...makeTask({ id: 5, title: "send message to customer", kind: "direct", assigned_agent: SUMI_REF, status: "QUEUED" }), children: [], messages: [], ...overrides };
}

function withCard(task: () => TaskDetail, extra: Record<string, unknown> = {}) {
  return mockFetch({
    ...BASE,
    "GET /api/chat/conversations": { body: [conversation(1, "Shop")] },
    "GET /api/chat/conversations/1/messages": {
      body: [message(1, "user", "@Sumi send message to customer"), message(2, "assistant", "Task **#5** was created for **Sumi**.", { task_id: 5, agent_id: 3 })],
    },
    "GET /api/tasks/5": () => ({ body: task() }),
    ...(extra as Record<string, never>),
  });
}

describe("task cards in the chat", () => {
  it("shows the task's title, agent and live status, with a link to the Task Center", async () => {
    let task = detail();
    withCard(() => task);
    renderApp("/?c=1");
    const card = await screen.findByTestId("chat-task-card");
    expect(await within(card).findByText("send message to customer")).toBeInTheDocument();
    expect(within(card).getByTestId("chat-task-agent")).toHaveTextContent("Sumi");
    expect(within(card).getByTestId("task-status")).toHaveTextContent("QUEUED");
    expect(within(card).getByRole("link", { name: /Open in Task Center/ })).toHaveAttribute("href", "/tasks?id=5");

    task = detail({ status: "SUCCEEDED", output: "[Demo] done" });
    act(() => MockEventSource.hint("tasks"));
    await waitFor(() => expect(within(card).getByTestId("task-status")).toHaveTextContent("SUCCEEDED"));
  });

  it("names the agent the Central Manager delegated to", async () => {
    const MANAGER = { ...SUMI_REF, id: 1, display_name: "Central Manager", is_central_manager: true };
    withCard(() =>
      detail({
        kind: "request",
        assigned_agent: MANAGER,
        status: "RUNNING",
        children: [makeTask({ id: 6, parent_task_id: 5, kind: "delegated", assigned_agent: SUMI_REF })],
      }),
    );
    renderApp("/?c=1");
    const card = await screen.findByTestId("chat-task-card");
    await waitFor(() => expect(within(card).getByTestId("chat-task-agent")).toHaveTextContent(/^Sumi$/));
  });

  it("approves through the approvals API, then shows the new status", async () => {
    let task = detail({ status: "WAITING_APPROVAL", pending_approval_id: 7 });
    const { callsTo } = withCard(() => task, {
      "GET /api/approvals/7": { body: makeApproval() },
      "POST /api/approvals/7/approve": () => {
        task = detail({ status: "RUNNING", pending_approval_id: null });
        return { body: makeApproval({ status: "APPROVED" }) };
      },
    });
    const user = renderApp("/?c=1");
    const box = await screen.findByTestId("chat-approval");
    expect(box).toHaveTextContent("Sumi asks: Send a message to customer");
    expect(box).toHaveTextContent("Risk: External message.");
    await user.click(within(box).getByRole("button", { name: "Approve" }));

    await waitFor(() => expect(callsTo("POST /api/approvals/7/approve")).toHaveLength(1));
    expect(callsTo("POST /api/approvals/7/approve")[0]!.json).toEqual({ note: "" });
    await waitFor(() => expect(screen.queryByTestId("chat-approval")).not.toBeInTheDocument());
    expect(within(screen.getByTestId("chat-task-card")).getByTestId("task-status")).toHaveTextContent("RUNNING");
  });

  it("rejects through the approvals API, and shows the server's refusal", async () => {
    let task = detail({ status: "WAITING_APPROVAL", pending_approval_id: 7 });
    let refuse = true;
    const { callsTo } = withCard(() => task, {
      "GET /api/approvals/7": { body: makeApproval() },
      "POST /api/approvals/7/reject": () => {
        if (refuse) return { status: 409, body: { detail: "This request was already decided." } };
        task = detail({ status: "FAILED", error: "'Send external message' was rejected by Chairman.", pending_approval_id: null });
        return { body: makeApproval({ status: "REJECTED" }) };
      },
    });
    const user = renderApp("/?c=1");
    const box = await screen.findByTestId("chat-approval");
    await user.click(within(box).getByRole("button", { name: "Reject" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("This request was already decided.");

    refuse = false;
    await user.click(within(screen.getByTestId("chat-approval")).getByRole("button", { name: "Reject" }));
    await waitFor(() => expect(callsTo("POST /api/approvals/7/reject")).toHaveLength(2));
    const card = screen.getByTestId("chat-task-card");
    await waitFor(() => expect(within(card).getByTestId("task-status")).toHaveTextContent("FAILED"));
    expect(card).toHaveTextContent("rejected by Chairman");
  });

  it("says so when the task no longer exists", async () => {
    mockFetch({
      ...BASE,
      "GET /api/chat/conversations": { body: [conversation(1, "Shop")] },
      "GET /api/chat/conversations/1/messages": { body: [message(2, "assistant", "Task #5 …", { task_id: 5 })] },
      "GET /api/tasks/5": { status: 404, body: { detail: "Task not found" } },
    });
    renderApp("/?c=1");
    expect(await screen.findByText("Task #5 is no longer in the village.")).toBeInTheDocument();
  });

  it("shows no card for an answer that created no task", async () => {
    mockFetch({
      ...BASE,
      "GET /api/chat/conversations": { body: [conversation(1, "x")] },
      "GET /api/chat/conversations/1/messages": { body: [message(2, "assistant", "**NOT DONE** — no task was created.")] },
    });
    renderApp("/?c=1");
    expect(await screen.findByTestId("assistant-message")).toHaveTextContent("NOT DONE");
    expect(screen.queryByTestId("chat-task-card")).not.toBeInTheDocument();
  });
});
