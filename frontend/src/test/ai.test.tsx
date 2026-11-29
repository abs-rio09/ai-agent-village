// M7-A: Settings → AI brain, the provider badge on chat messages, and the message shown when
// Gemini could not answer.

import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import type { AiSettings, ChatMessage } from "../api";
import App from "../App";
import { SessionProvider } from "../session";
import { ACTIVITY_ROUTE, AI_DEMO, HEALTH, STATS, USER, VILLAGE, mockFetch, sseResponse } from "./helpers";

const BADGE = "Gemini (free tier — Google may use this data)";
const GEMINI_RADIO = /^Gemini \(free tier — Google may use this data\)/;

function renderApp(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <SessionProvider>
        <App />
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
  [ACTIVITY_ROUTE]: { body: [] },
  "GET /api/auth/sessions": { body: [] },
};

const WITH_KEY: AiSettings = { ...AI_DEMO, gemini: { ...AI_DEMO.gemini, key_set: true, key_last4: "wxyz" } };
const GEMINI_ON: AiSettings = { ...WITH_KEY, brain: "gemini" };

function message(id: number, role: ChatMessage["role"], content: string, provider: string | null): ChatMessage {
  return { id, conversation_id: 1, role, content, provider, agent_id: null, task_id: null, created_at: "2026-11-29T01:00:00Z" };
}

describe("Settings → AI brain", () => {
  it("starts on Demo; Gemini cannot be chosen before a key is saved", async () => {
    mockFetch({ ...BASE, "GET /api/ai/settings": { body: AI_DEMO } });
    renderApp("/settings");
    const section = await screen.findByRole("region", { name: "AI brain" });
    expect(await within(section).findByTestId("key-status")).toHaveTextContent("No key set.");
    expect(within(section).getByRole("radio", { name: /^Demo/ })).toBeChecked();
    expect(within(section).getByRole("radio", { name: GEMINI_RADIO })).toBeDisabled();
    expect(within(section).getByRole("button", { name: "Test connection" })).toBeDisabled();
    expect(section).toHaveTextContent("Google may use what you send to improve its products");
    expect(section).toHaveTextContent("NOT tested by the owner yet");
  });

  it("saves the key, then shows only 'Key set ✓' and the last 4 characters", async () => {
    const secret = "AIzaTEST-secret-key-1234567890-wxyz";
    const { callsTo } = mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: AI_DEMO },
      "PUT /api/ai/gemini-key": { body: WITH_KEY },
    });
    const user = renderApp("/settings");
    const input = await screen.findByLabelText("Paste the key");
    expect(input).toHaveAttribute("type", "password");
    await user.type(input, `  ${secret} `);
    await user.click(screen.getByRole("button", { name: "Save key" }));

    await waitFor(() => expect(screen.getByTestId("key-status")).toHaveTextContent("Key set ✓ ····wxyz"));
    expect(callsTo("PUT /api/ai/gemini-key")[0]!.json).toEqual({ api_key: secret });
    expect(screen.getByLabelText("Replace the key")).toHaveValue(""); // the field is emptied
    expect(document.body.textContent).not.toContain(secret);
    expect(screen.getByRole("radio", { name: GEMINI_RADIO })).toBeEnabled();
  });

  it("switches the brain to Gemini and back", async () => {
    const { callsTo } = mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: WITH_KEY },
      "PUT /api/ai/brain": (init) => ({ body: JSON.parse(String(init?.body)).brain === "gemini" ? GEMINI_ON : WITH_KEY }),
    });
    const user = renderApp("/settings");
    await user.click(await screen.findByRole("radio", { name: GEMINI_RADIO }));
    await waitFor(() => expect(screen.getByRole("radio", { name: GEMINI_RADIO })).toBeChecked());
    await user.click(screen.getByRole("radio", { name: /^Demo/ }));
    await waitFor(() => expect(screen.getByRole("radio", { name: /^Demo/ })).toBeChecked());
    expect(callsTo("PUT /api/ai/brain").map((call) => call.json)).toEqual([{ brain: "gemini" }, { brain: "demo" }]);
  });

  it("Test connection shows OK, or the error in plain words", async () => {
    let result = { ok: true, message: "Connected: Google answered with model gemini-3.8-flash.", kind: "ok" };
    mockFetch({ ...BASE, "GET /api/ai/settings": { body: WITH_KEY }, "POST /api/ai/test": () => ({ body: result }) });
    const user = renderApp("/settings");
    await user.click(await screen.findByRole("button", { name: "Test connection" }));
    expect(await screen.findByTestId("ai-test-result")).toHaveTextContent("OK — Connected: Google answered with model gemini-3.8-flash.");

    result = { ok: false, message: "Gemini's free-tier limit is used up for now (HTTP 429).", kind: "rate_limit" };
    await user.click(screen.getByRole("button", { name: "Test connection" }));
    await waitFor(() => expect(screen.getByTestId("ai-test-result")).toHaveTextContent("Failed — Gemini's free-tier limit is used up"));
  });

  it("removes the key", async () => {
    const { callsTo } = mockFetch({ ...BASE, "GET /api/ai/settings": { body: GEMINI_ON }, "DELETE /api/ai/gemini-key": { body: AI_DEMO } });
    const user = renderApp("/settings");
    await user.click(await screen.findByRole("button", { name: "Remove key" }));
    await waitFor(() => expect(screen.getByTestId("key-status")).toHaveTextContent("No key set."));
    expect(callsTo("DELETE /api/ai/gemini-key")).toHaveLength(1);
    expect(screen.getByRole("radio", { name: /^Demo/ })).toBeChecked();
  });
});

describe("chat with the AI brain", () => {
  it("every assistant message shows which brain answered", async () => {
    mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: GEMINI_ON },
      "GET /api/chat/conversations": { body: [{ id: 1, title: "Mixed", created_at: "2026-11-29T01:00:00Z", updated_at: "2026-11-29T01:00:00Z" }] },
      "GET /api/chat/conversations/1/messages": {
        body: [
          message(1, "user", "status", null),
          message(2, "assistant", "Village status …", "demo"),
          message(3, "user", "What is the capital of France?", null),
          message(4, "assistant", "Paris.", "gemini"),
        ],
      },
    });
    renderApp("/?c=1");
    await waitFor(() => expect(screen.getAllByTestId("assistant-message")).toHaveLength(2));
    const badges = screen.getAllByTestId("provider-badge").map((badge) => badge.textContent);
    expect(badges).toEqual(["Demo", BADGE]);
    expect(screen.getAllByTestId("user-message").every((item) => !within(item).queryByTestId("provider-badge"))).toBe(true);
  });

  it("the empty chat says which brain answers", async () => {
    mockFetch({ ...BASE, "GET /api/ai/settings": { body: GEMINI_ON }, "GET /api/chat/conversations": { body: [] } });
    renderApp("/");
    expect(await screen.findByText(/Open questions are answered by Gemini/)).toBeInTheDocument();
  });

  it("when Gemini could not answer, the reply comes from Demo and the reason is shown", async () => {
    let saved: ChatMessage[] = [];
    let stream: ReturnType<typeof sseResponse> | null = null;
    const fallback = "**Gemini could not answer:** Gemini's free-tier limit is used up for now (HTTP 429).\n\nThis reply comes from Demo mode instead.";
    mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: GEMINI_ON },
      "GET /api/chat/conversations": { body: [{ id: 1, title: "Joke", created_at: "2026-11-29T01:00:00Z", updated_at: "2026-11-29T01:00:00Z" }] },
      "GET /api/chat/conversations/1/messages": () => ({ body: saved }),
      "POST /api/chat/conversations/1/messages": (init) => {
        stream = sseResponse(init?.signal);
        return { body: null, raw: stream.response };
      },
    });
    const user = renderApp("/?c=1");
    await user.type(await screen.findByRole("textbox", { name: "Message" }), "Tell me a joke{Enter}");
    await waitFor(() => expect(stream).not.toBeNull());
    saved = [message(1, "user", "Tell me a joke", null), message(2, "assistant", fallback, "demo")];
    act(() => {
      stream!.send("token", { text: fallback });
      stream!.send("done", {
        message_id: 2,
        user_message_id: 1,
        provider: "demo",
        task_id: null,
        notice: "Gemini's free-tier limit is used up for now (HTTP 429).",
      });
      stream!.close();
    });
    expect(await screen.findByTestId("chat-notice")).toHaveTextContent(
      "Gemini could not answer, so Demo replied: Gemini's free-tier limit is used up for now (HTTP 429).",
    );
    const answer = screen.getByTestId("assistant-message");
    expect(answer).toHaveTextContent("Gemini could not answer:");
    expect(within(answer).getByTestId("provider-badge")).toHaveTextContent("Demo");
    expect(document.body.textContent).not.toMatch(/Traceback|Error:/);
  });
});
