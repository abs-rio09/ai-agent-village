import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router";
import { describe, expect, it } from "vitest";

import type { ChatMessage, Conversation } from "../api";
import App from "../App";
import { SessionProvider } from "../session";
import { HEALTH, MockEventSource, STATS, USER, VILLAGE, mockFetch, sseResponse } from "./helpers";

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
    expect(await screen.findByTestId("strip-running")).toHaveTextContent("2");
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
    await waitFor(() => expect(screen.getByTestId("assistant-message")).toHaveTextContent("Village Assistant"));
    expect(screen.getByTestId("assistant-message").querySelector("strong")).toHaveTextContent("Village Assistant");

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
