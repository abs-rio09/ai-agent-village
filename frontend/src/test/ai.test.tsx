// M7 (D-AI-01 revised): Settings → AI brain (Demo / Ollama switch, model list, Test connection),
// the provider badge on chat messages, and the message shown when Ollama could not answer.

import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import type { AiSettings, ChatMessage } from "../api";
import App from "../App";
import { SessionProvider } from "../session";
import { ACTIVITY_ROUTE, AI_DEMO, HEALTH, STATS, USER, VILLAGE, mockFetch, sseResponse } from "./helpers";

const MODEL = "qwen2.5:1.5b";
const BADGE = `Ollama · ${MODEL} (local)`;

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

const MODELS = { models: [MODEL, "phi3:mini"], error: null };

const BASE = {
  "GET /api/setup/status": { body: { setup_completed: true } },
  "GET /api/auth/me": { body: USER },
  "GET /api/village": { body: VILLAGE },
  "GET /api/health": { body: HEALTH },
  "GET /api/approvals/pending-count": { body: { pending: 0 } },
  "GET /api/stats/overview": { body: STATS },
  [ACTIVITY_ROUTE]: { body: [] },
  "GET /api/auth/sessions": { body: [] },
  "GET /api/ai/ollama-models": { body: MODELS },
};

const OLLAMA_ON: AiSettings = { ...AI_DEMO, brain: "ollama" };
const withModel = (settings: AiSettings, model: string): AiSettings => ({
  ...settings,
  ollama: { ...settings.ollama, model, badge: `Ollama · ${model} (local)` },
});

function message(id: number, role: ChatMessage["role"], content: string, provider: string | null, model: string | null = null): ChatMessage {
  return { id, conversation_id: 1, role, content, provider, model, agent_id: null, task_id: null, created_at: "2026-11-29T01:00:00Z" };
}

describe("Settings → AI brain", () => {
  it("starts on Demo; Ollama can be chosen; Claude API is a disabled 'later' item (shown with upcoming features on)", async () => {
    mockFetch({ ...BASE, "GET /api/ai/settings": { body: AI_DEMO }, "GET /api/preferences": { body: { show_upcoming: true } } });
    renderApp("/settings");
    const section = await screen.findByRole("region", { name: "AI brain" });
    expect(await within(section).findByRole("radio", { name: /^Demo/ })).toBeChecked();
    expect(within(section).getByRole("radio", { name: /^Ollama \(local\)/ })).toBeEnabled();
    expect(await within(section).findByRole("radio", { name: /^Claude API — later/ })).toBeDisabled();
    expect(section).toHaveTextContent("http://127.0.0.1:11434");
    expect(section).toHaveTextContent("last 6 messages as context, 2048-token context");
    expect(section.textContent?.toLowerCase()).not.toContain("api key");
  });

  it("switches the brain to Ollama and back", async () => {
    const { callsTo } = mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: AI_DEMO },
      "PUT /api/ai/brain": (init) => ({ body: JSON.parse(String(init?.body)).brain === "ollama" ? OLLAMA_ON : AI_DEMO }),
    });
    const user = renderApp("/settings");
    await user.click(await screen.findByRole("radio", { name: /^Ollama \(local\)/ }));
    await waitFor(() => expect(screen.getByRole("radio", { name: /^Ollama \(local\)/ })).toBeChecked());
    await user.click(screen.getByRole("radio", { name: /^Demo/ }));
    await waitFor(() => expect(screen.getByRole("radio", { name: /^Demo/ })).toBeChecked());
    expect(callsTo("PUT /api/ai/brain").map((call) => call.json)).toEqual([{ brain: "ollama" }, { brain: "demo" }]);
  });

  it("lists the pulled models from Ollama and saves the chosen one", async () => {
    const { callsTo } = mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: OLLAMA_ON },
      "PUT /api/ai/ollama-model": (init) => ({ body: withModel(OLLAMA_ON, JSON.parse(String(init?.body)).model) }),
    });
    const user = renderApp("/settings");
    const select = await screen.findByLabelText("Model");
    await waitFor(() => expect(within(select).getAllByRole("option").map((option) => option.textContent)).toEqual(["phi3:mini", MODEL]));
    expect(select).toHaveValue(MODEL);
    await user.selectOptions(select, "phi3:mini");
    await waitFor(() => expect(screen.getByLabelText("Model")).toHaveValue("phi3:mini"));
    expect(callsTo("PUT /api/ai/ollama-model").map((call) => call.json)).toEqual([{ model: "phi3:mini" }]);
  });

  it("says so when Ollama is not running or the model is not pulled", async () => {
    let models: { models: string[]; error: string | null } = {
      models: [],
      error: "Ollama is not running on this PC (nothing answers on 127.0.0.1:11434).",
    };
    mockFetch({ ...BASE, "GET /api/ai/settings": { body: OLLAMA_ON }, "GET /api/ai/ollama-models": () => ({ body: models }) });
    const user = renderApp("/settings");
    expect(await screen.findByTestId("ollama-models-error")).toHaveTextContent("Ollama is not running");
    expect(screen.getByLabelText("Model")).toHaveValue(MODEL); // the saved model stays selectable

    models = { models: ["phi3:mini"], error: null };
    await user.click(screen.getByRole("button", { name: "Refresh list" }));
    expect(await screen.findByTestId("ollama-model-missing")).toHaveTextContent(`ollama pull ${MODEL}`);
    expect(screen.queryByTestId("ollama-models-error")).not.toBeInTheDocument();
  });

  it("Test connection shows OK with the time taken, or the error in plain words", async () => {
    let result = { ok: true, message: `Ollama answered with ${MODEL} in 2.4 s (it said "OK").`, kind: "ok", seconds: 2.4 };
    mockFetch({ ...BASE, "GET /api/ai/settings": { body: AI_DEMO }, "POST /api/ai/test": () => ({ body: result }) });
    const user = renderApp("/settings");
    await user.click(await screen.findByRole("button", { name: "Test connection" }));
    expect(await screen.findByTestId("ai-test-result")).toHaveTextContent(`OK — Ollama answered with ${MODEL} in 2.4 s`);

    result = { ok: false, message: `The model '${MODEL}' is not pulled in Ollama.`, kind: "model_missing", seconds: null as unknown as number };
    await user.click(screen.getByRole("button", { name: "Test connection" }));
    await waitFor(() => expect(screen.getByTestId("ai-test-result")).toHaveTextContent("Failed — The model 'qwen2.5:1.5b' is not pulled"));
  });
});

describe("chat with the AI brain", () => {
  it("every assistant message shows which brain answered", async () => {
    mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: OLLAMA_ON },
      "GET /api/chat/conversations": { body: [{ id: 1, title: "Mixed", created_at: "2026-11-29T01:00:00Z", updated_at: "2026-11-29T01:00:00Z" }] },
      "GET /api/chat/conversations/1/messages": {
        body: [
          message(1, "user", "status", null),
          message(2, "assistant", "Village status …", "demo"),
          message(3, "user", "What is the capital of France?", null),
          message(4, "assistant", "Paris.", "ollama", MODEL),
        ],
      },
    });
    renderApp("/?c=1");
    await waitFor(() => expect(screen.getAllByTestId("assistant-message")).toHaveLength(2));
    const badges = screen.getAllByTestId("provider-badge").map((badge) => badge.textContent);
    expect(badges).toEqual(["Demo", BADGE]);
    expect(screen.getAllByTestId("user-message").every((item) => !within(item).queryByTestId("provider-badge"))).toBe(true);
  });

  it("the brain chip under the input says which brain answers and links to Settings → AI brain", async () => {
    mockFetch({ ...BASE, "GET /api/ai/settings": { body: OLLAMA_ON }, "GET /api/chat/conversations": { body: [] } });
    renderApp("/");
    const chip = await screen.findByTestId("brain-chip");
    await waitFor(() => expect(chip).toHaveTextContent(`Ollama · ${MODEL}`));
    expect(chip).toHaveAttribute("href", "/settings#ai-brain");
  });

  it("with Ollama on, \"help\" (fixed rules) gets the Rules badge, not Demo", async () => {
    let saved: ChatMessage[] = [];
    let stream: ReturnType<typeof sseResponse> | null = null;
    mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: OLLAMA_ON },
      "GET /api/chat/conversations": { body: [{ id: 1, title: "Q", created_at: "2026-11-29T01:00:00Z", updated_at: "2026-11-29T01:00:00Z" }] },
      "GET /api/chat/conversations/1/messages": () => ({ body: saved }),
      "POST /api/chat/conversations/1/messages": (init) => {
        stream = sseResponse(init?.signal);
        return { body: null, raw: stream.response };
      },
    });
    const user = renderApp("/?c=1");
    await user.type(await screen.findByRole("textbox", { name: "Message" }), "help{Enter}");
    await waitFor(() => expect(stream).not.toBeNull());
    act(() => {
      stream!.send("token", { text: "Village Assistant — Ollama (local)." });
      stream!.send("done", { message_id: 2, user_message_id: 1, provider: "rules", model: null, task_id: null, notice: null });
    });
    await waitFor(() => expect(screen.getByTestId("provider-badge")).toHaveTextContent(/^Rules$/));
    saved = [message(1, "user", "help", null), message(2, "assistant", "Village Assistant — Ollama (local).", "rules")];
    act(() => stream!.close());
    await waitFor(() => expect(screen.queryByText("writing…")).not.toBeInTheDocument());
    expect(screen.getByTestId("provider-badge")).toHaveTextContent(/^Rules$/);
  });

  it("saved rule replies say Rules, AI answers say Ollama · <model> (local), Demo replies say Demo", async () => {
    mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: OLLAMA_ON },
      "GET /api/chat/conversations": { body: [{ id: 1, title: "Q", created_at: "2026-11-29T01:00:00Z", updated_at: "2026-11-29T01:00:00Z" }] },
      "GET /api/chat/conversations/1/messages": {
        body: [
          message(1, "user", "status", null),
          message(2, "assistant", "Village status.", "rules"),
          message(3, "user", "Capital of France?", null),
          message(4, "assistant", "Paris.", "ollama", MODEL),
          message(5, "user", "older question", null),
          message(6, "assistant", "Demo answer.", "demo"),
        ],
      },
    });
    renderApp("/?c=1");
    await waitFor(() => expect(screen.getAllByTestId("provider-badge")).toHaveLength(3));
    expect(screen.getAllByTestId("provider-badge").map((badge) => badge.textContent)).toEqual(["Rules", BADGE, "Demo"]);
  });

  it("/settings#ai-brain scrolls the section to just below the sticky header, not under it", async () => {
    const scrolled: Element[] = [];
    const original = Element.prototype.scrollIntoView;
    Element.prototype.scrollIntoView = function (this: Element) {
      scrolled.push(this);
    };
    try {
      mockFetch({ ...BASE, "GET /api/ai/settings": { body: AI_DEMO } });
      renderApp("/settings#ai-brain");
      const section = await screen.findByRole("region", { name: "AI brain" });
      await waitFor(() => expect(scrolled).toContain(section));
      expect(section).toHaveAttribute("id", "ai-brain");
      // the header is min-h-16 (4rem) + the safe-area inset; the margin is 5rem + the same inset
      expect(screen.getByRole("banner").className).toContain("min-h-16");
      expect(section.className).toContain("scroll-mt-[calc(5rem+env(safe-area-inset-top))]");
    } finally {
      Element.prototype.scrollIntoView = original;
    }
  });

  it("a streamed Ollama answer gets the model badge", async () => {
    let saved: ChatMessage[] = [];
    let stream: ReturnType<typeof sseResponse> | null = null;
    mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: OLLAMA_ON },
      "GET /api/chat/conversations": { body: [{ id: 1, title: "Q", created_at: "2026-11-29T01:00:00Z", updated_at: "2026-11-29T01:00:00Z" }] },
      "GET /api/chat/conversations/1/messages": () => ({ body: saved }),
      "POST /api/chat/conversations/1/messages": (init) => {
        stream = sseResponse(init?.signal);
        return { body: null, raw: stream.response };
      },
    });
    const user = renderApp("/?c=1");
    await user.type(await screen.findByRole("textbox", { name: "Message" }), "Capital of France?{Enter}");
    await waitFor(() => expect(stream).not.toBeNull());
    act(() => {
      stream!.send("token", { text: "Paris." });
      stream!.send("done", { message_id: 2, user_message_id: 1, provider: "ollama", model: MODEL, task_id: null, notice: null });
    });
    await waitFor(() => expect(screen.getByTestId("provider-badge")).toHaveTextContent(BADGE));
    saved = [message(1, "user", "Capital of France?", null), message(2, "assistant", "Paris.", "ollama", MODEL)];
    act(() => stream!.close());
    await waitFor(() => expect(screen.getByTestId("provider-badge")).toHaveTextContent(BADGE));
    expect(screen.queryByTestId("chat-notice")).not.toBeInTheDocument();
  });

  it("when Ollama could not answer, the reply comes from Demo and the reason is shown", async () => {
    let saved: ChatMessage[] = [];
    let stream: ReturnType<typeof sseResponse> | null = null;
    const reason = "Ollama is not running on this PC (nothing answers on 127.0.0.1:11434).";
    const fallback = `**Ollama could not answer:** ${reason}\n\nThis reply comes from Demo mode instead.`;
    mockFetch({
      ...BASE,
      "GET /api/ai/settings": { body: OLLAMA_ON },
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
      stream!.send("done", { message_id: 2, user_message_id: 1, provider: "demo", model: null, task_id: null, notice: reason });
      stream!.close();
    });
    expect(await screen.findByTestId("chat-notice")).toHaveTextContent(`Ollama could not answer, so Demo replied: ${reason}`);
    const answer = screen.getByTestId("assistant-message");
    expect(answer).toHaveTextContent("Ollama could not answer:");
    expect(within(answer).getByTestId("provider-badge")).toHaveTextContent("Demo");
    expect(document.body.textContent).not.toMatch(/Traceback|Error:/);
  });
});
