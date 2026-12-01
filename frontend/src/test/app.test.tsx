import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { api } from "../api";
import App from "../App";
import { ALL_PAGES, BUILT_MILESTONE, isBuilt } from "../nav";
import { SessionProvider } from "../session";
import { AI_DEMO, HEALTH, STATS, USER, VILLAGE, mockFetch, ACTIVITY_ROUTE } from "./helpers";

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

const PAGE_COUNT = 24; // Chat + the SPEC's 22 without Agent Chat + Audit Log + Schedules

const AUTHED = {
  "GET /api/approvals/pending-count": { body: { pending: 0 } },
  "GET /api/setup/status": { body: { setup_completed: true } },
  "GET /api/auth/me": { body: USER },
  "GET /api/village": { body: VILLAGE },
  "GET /api/health": { body: HEALTH },
  "GET /api/stats/overview": { body: STATS },
  [ACTIVITY_ROUTE]: { body: [] },
  "GET /api/chat/conversations": { body: [] },
  "GET /api/ai/settings": { body: AI_DEMO },
  "GET /api/preferences": { body: { show_upcoming: false } },
};
/** Settings → "Show upcoming features" on (DEV-UX-02). */
const UPCOMING = { ...AUTHED, "GET /api/preferences": { body: { show_upcoming: true } } };

const UNAUTHORIZED = { status: 401, body: { detail: "Not authenticated" } };

describe("routing", () => {
  it("redirects a protected route to /login when /api/auth/me is 401", async () => {
    const { callsTo } = mockFetch({
      "GET /api/setup/status": { body: { setup_completed: true } },
      "GET /api/auth/me": UNAUTHORIZED,
    });
    renderApp("/tasks");

    expect(await screen.findByRole("heading", { name: "Welcome back, Chairman" })).toBeInTheDocument();
    expect(screen.getByLabelText("Username")).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Village pages" })).not.toBeInTheDocument();
    expect(callsTo("GET /api/auth/me")).toHaveLength(1);
    expect(callsTo("GET /api/auth/me")[0]!.init?.credentials).toBe("include");
  });

  it("sends everything to the setup wizard until setup is completed", async () => {
    const { fetchMock } = mockFetch({ "GET /api/setup/status": { body: { setup_completed: false } } });
    renderApp("/login");

    expect(await screen.findByRole("heading", { name: "Found your AI Agent Village" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Village & Chairman" })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1); // /api/auth/me is not even asked
  });

  it("keeps a finished village away from /setup", async () => {
    mockFetch(AUTHED);
    renderApp("/setup");
    expect(await screen.findByRole("textbox", { name: "Message" })).toBeInTheDocument(); // the Chat home
  });

  it("shows an error screen with retry when the server is unreachable", async () => {
    mockFetch({ "GET /api/setup/status": { status: 500, body: { detail: "boom" } } });
    renderApp("/");
    expect(await screen.findByRole("alert")).toHaveTextContent("boom");
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});

describe("app shell", () => {
  it("shows the village name, AI badge and only backend data on the overview", async () => {
    mockFetch(AUTHED);
    renderApp("/overview");

    expect(await screen.findByTestId("village-name")).toHaveTextContent("Shantipur");
    expect(await screen.findByTestId("ai-mode-badge")).toHaveTextContent(/^Demo$/);

    const main = screen.getByRole("main");
    expect(await within(main).findByRole("heading", { level: 1, name: "Shantipur" })).toBeInTheDocument();
    expect(within(main).getAllByText("Riyan").length).toBeGreaterThan(0);
    expect(within(main).getByText("Asia/Dhaka")).toBeInTheDocument();
    expect(await within(main).findByTestId("health-status")).toHaveTextContent("ok");
    expect(within(main).getByText("9.9.9-test")).toBeInTheDocument(); // straight from /api/health
    expect(within(main).getByText("wal")).toBeInTheDocument();
  });

  it("shows a dash, not a number, when the counts cannot be loaded", async () => {
    mockFetch({ ...AUTHED, "GET /api/stats/overview": { status: 500, body: { detail: "stats exploded" } } });
    renderApp("/overview");
    const main = await screen.findByRole("main");
    expect(await within(main).findByText("stats exploded")).toBeInTheDocument();
    expect(within(main).getByTestId("stat-upazilas")).toHaveTextContent("—");
  });

  it.each([
    ["demo", "ollama", "Demo"],
    ["ollama", "demo", "Ollama"],
  ] as const)("the header pill shows the active chat brain (%s), not the wizard's ai_mode", async (brain, wizardMode, label) => {
    // DEV-UI-02: same source as the chip under the chat input (GET /api/ai/settings)
    mockFetch({ ...AUTHED, "GET /api/village": { body: { ...VILLAGE, ai_mode: wizardMode } }, "GET /api/ai/settings": { body: { ...AI_DEMO, brain } } });
    renderApp("/");
    const pill = await screen.findByTestId("ai-mode-badge");
    expect(pill).toHaveTextContent(new RegExp(`^${label}$`));
    await waitFor(() => expect(screen.getByTestId("brain-chip")).toHaveTextContent(new RegExp(`^${label}`))); // the chip agrees
  });

  it("the header pill follows a change made in Settings → AI brain at once", async () => {
    let brain: "demo" | "ollama" = "demo";
    mockFetch({
      ...AUTHED,
      "GET /api/ai/settings": () => ({ body: { ...AI_DEMO, brain } }),
      "GET /api/auth/sessions": { body: [] },
      "GET /api/ai/ollama-models": { body: { models: ["qwen2.5:1.5b"], error: null } },
      "PUT /api/ai/brain": (init) => {
        brain = JSON.parse(String(init?.body)).brain;
        return { body: { ...AI_DEMO, brain } };
      },
    });
    const user = renderApp("/settings");
    expect(await screen.findByTestId("ai-mode-badge")).toHaveTextContent(/^Demo$/);
    const section = await screen.findByRole("region", { name: "AI brain" });
    await user.click(await within(section).findByRole("radio", { name: /^Ollama/ }));
    await waitFor(() => expect(screen.getByTestId("ai-mode-badge")).toHaveTextContent(/^Ollama$/));
    await user.click(within(section).getByRole("radio", { name: /^Demo/ }));
    await waitFor(() => expect(screen.getByTestId("ai-mode-badge")).toHaveTextContent(/^Demo$/));
  });

  it("no longer marks the pages built in M2, M3 and M4 as coming later", async () => {
    mockFetch(UPCOMING);
    renderApp("/overview");
    const nav = await screen.findByRole("navigation", { name: "Village pages" });
    const built = [
      "Chat", "Overview", "Map", "Organization", "Agents", "Tasks", "Approvals", "Memory", "Schedules", "Settings",
      "Union Management", "Ward & Office Management", "Agent Profile", "Audit Log", "Documents",
    ];
    for (const label of built) {
      expect(within(nav).getByRole("link", { name: label })).toBeInTheDocument(); // no "M<n>" badge in the name
    }
    expect(BUILT_MILESTONE).toBe(6);
    // still honest placeholders, numbered in the v2 order (D-V2-01)
    expect(within(nav).queryByRole("link", { name: /^Agent Chat/ })).not.toBeInTheDocument(); // the Chat home replaced it
    expect(await within(nav).findByRole("link", { name: /^AI Model Settings\s*M7$/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /^Communication History\s*M9$/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /^Commerce Dashboard\s*M11$/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /^Integration Settings\s*M13$/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /^Backup & Restore\s*M12$/ })).toBeInTheDocument();
  });

  it("hides every page that is not built yet by default (DEV-UX-02)", async () => {
    const { callsTo } = mockFetch(AUTHED);
    renderApp("/overview");
    const nav = await screen.findByRole("navigation", { name: "Village pages" });
    await waitFor(() => expect(callsTo("GET /api/preferences").length).toBeGreaterThan(0));
    const built = ALL_PAGES.filter(isBuilt);
    expect(within(nav).getAllByRole("link")).toHaveLength(built.length);
    expect(within(nav).queryByRole("link", { name: /^AI Model Settings/ })).not.toBeInTheDocument();
    expect(within(nav).queryByText(/^M\d+$/)).not.toBeInTheDocument(); // no "coming" badge at all
    for (const page of built) expect(within(nav).getByRole("link", { name: page.label })).toBeInTheDocument();
  });

  it("with \"Show upcoming features\" on, lists every page: Chat, Control Room and More", async () => {
    mockFetch(UPCOMING);
    renderApp("/overview");
    const nav = await screen.findByRole("navigation", { name: "Village pages" });
    expect(ALL_PAGES).toHaveLength(PAGE_COUNT);
    expect(new Set(ALL_PAGES.map((page) => page.path)).size).toBe(PAGE_COUNT);
    await waitFor(() => expect(within(nav).getAllByRole("link")).toHaveLength(PAGE_COUNT));
    for (const page of ALL_PAGES) {
      expect(within(nav).getByRole("link", { name: new RegExp(`^${page.label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(\\s*M\\d+)?$`) })).toBeInTheDocument();
    }
    expect(within(nav).getAllByText(/^(Assistant|Control Room|More)$/).map((label) => label.textContent)).toEqual(["Assistant", "Control Room", "More"]);
  });

  it("shows 'Coming in M<n>' with no data for pages that are not built", async () => {
    const { callsTo, fetchMock } = mockFetch(UPCOMING);
    const user = renderApp("/overview");
    const nav = await screen.findByRole("navigation", { name: "Village pages" });

    await waitFor(() => expect(callsTo("GET /api/health")).toHaveLength(2)); // the overview and the header's connection check
    const link = await within(nav).findByRole("link", { name: /^AI Model Settings/ });
    const before = fetchMock.mock.calls.length;
    await user.click(link);
    const main = screen.getByRole("main");
    expect(await within(main).findByRole("heading", { level: 1, name: "AI Model Settings" })).toBeInTheDocument();
    expect(within(main).getByText("Coming in M7")).toBeInTheDocument();
    expect(within(main).queryByRole("table")).not.toBeInTheDocument();
    expect(fetchMock.mock.calls).toHaveLength(before); // the placeholder asked the server for nothing

    for (const page of ALL_PAGES.filter((candidate) => !isBuilt(candidate))) {
      await user.click(within(nav).getByRole("link", { name: new RegExp(`^${page.label}`) }));
      expect(within(main).getByText(`Coming in M${page.milestone}`)).toBeInTheDocument();
    }
  });

  it("logs out and returns to the login page", async () => {
    const { callsTo } = mockFetch({ ...AUTHED, "POST /api/auth/logout": { body: { ok: true } } });
    const user = renderApp("/overview");
    await user.click(await screen.findByRole("button", { name: "Log out" }));

    expect(await screen.findByRole("heading", { name: "Welcome back, Chairman" })).toBeInTheDocument();
    expect(callsTo("POST /api/auth/logout")).toHaveLength(1);
  });

  it("returns to /login when a later API call answers 401 (expired session)", async () => {
    let healthy = true;
    mockFetch({
      ...AUTHED,
      "GET /api/health": () => (healthy ? { body: HEALTH } : UNAUTHORIZED),
    });
    const user = renderApp("/overview");
    expect(await screen.findByTestId("health-status")).toHaveTextContent("ok");

    healthy = false;
    await user.click(screen.getByRole("button", { name: "Check again" }));
    expect(await screen.findByRole("heading", { name: "Welcome back, Chairman" })).toBeInTheDocument();
  });
});

describe("api client", () => {
  it("turns FastAPI validation errors into field errors", async () => {
    mockFetch({
      "GET /api/village": {
        status: 422,
        body: { detail: [{ loc: ["body", "password"], msg: "String should have at least 10 characters", type: "string_too_short" }] },
      },
    });
    await expect(api.village()).rejects.toMatchObject({
      status: 422,
      fieldErrors: { password: "String should have at least 10 characters" },
    });
  });

  it("reports an unreachable server as status 0", async () => {
    mockFetch({});
    await expect(api.health()).rejects.toMatchObject({ status: 0 });
  });
});
