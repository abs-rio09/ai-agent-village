import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import App from "../App";
import type { DeviceSession } from "../api";
import { ALL_PAGES, isBuilt } from "../nav";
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

const THIS: DeviceSession = {
  id: 1,
  device: "Chrome on Linux",
  created_at: "2026-11-16T08:00:00Z",
  last_seen_at: "2026-11-16T09:30:00Z",
  expires_at: "2026-11-23T08:00:00Z",
  current: true,
};
const PHONE: DeviceSession = { ...THIS, id: 2, device: "Chrome on Android", current: false };
const OLD: DeviceSession = { ...THIS, id: 3, device: "Unknown device", last_seen_at: null, current: false };

function routes(sessions: DeviceSession[]): Parameters<typeof mockFetch>[0] {
  return {
    "GET /api/setup/status": { body: { setup_completed: true } },
    "GET /api/auth/me": { body: USER },
    "GET /api/village": { body: VILLAGE },
    "GET /api/health": { body: HEALTH },
    "GET /api/stats/overview": { body: STATS },
    [ACTIVITY_ROUTE]: { body: [] },
    "GET /api/auth/sessions": { body: sessions },
    "GET /api/ai/settings": { body: AI_DEMO },
    "GET /api/ai/ollama-models": { body: { models: ["qwen2.5:1.5b"], error: null } },
  };
}

describe("Devices & sessions", () => {
  it("lists the logged-in devices with created, last seen and 'This device'", async () => {
    mockFetch(routes([THIS, PHONE, OLD]));
    renderApp("/settings");

    const section = await screen.findByRole("region", { name: "Devices & sessions" });
    const items = await within(section).findAllByRole("listitem");
    expect(items.map((item) => item.getAttribute("aria-label"))).toEqual(["Chrome on Linux", "Chrome on Android", "Unknown device"]);

    expect(within(items[0]!).getByText("This device")).toBeInTheDocument();
    expect(within(items[0]!).queryByRole("button")).not.toBeInTheDocument(); // this device is ended with Log out
    expect(items[0]).toHaveTextContent(/logged in .*2026.* · last seen .*2026/);
    expect(within(items[1]!).queryByText("This device")).not.toBeInTheDocument();
    expect(within(items[1]!).getByRole("button", { name: "Revoke Chrome on Android" })).toBeInTheDocument();
    expect(items[2]).toHaveTextContent("last seen —"); // never seen since the feature exists
    expect(within(section).getByRole("button", { name: "Log out all other devices" })).toBeEnabled();

    // the page names only what is built (DEV-UX-02: upcoming features are hidden by default)
    expect(screen.getByRole("main")).not.toHaveTextContent("coming in M12");
    const settings = ALL_PAGES.find((page) => page.id === "settings")!;
    expect(isBuilt(settings)).toBe(true);
    expect(settings.milestone).toBe(12); // v2 order (D-V2-01): Operations
  });

  it("revokes one device", async () => {
    const table = routes([THIS, PHONE]);
    table["POST /api/auth/sessions/2/revoke"] = () => {
      table["GET /api/auth/sessions"] = { body: [THIS] };
      return { body: { revoked: 1 } };
    };
    const { callsTo } = mockFetch(table);
    const user = renderApp("/settings");

    const section = await screen.findByRole("region", { name: "Devices & sessions" });
    await user.click(await within(section).findByRole("button", { name: "Revoke Chrome on Android" }));

    await waitFor(() => expect(within(section).getAllByRole("listitem")).toHaveLength(1));
    expect(callsTo("POST /api/auth/sessions/2/revoke")).toHaveLength(1);
    expect(within(section).getByRole("status")).toHaveTextContent("Logged out Chrome on Android.");
    expect(within(section).getByRole("button", { name: "Log out all other devices" })).toBeDisabled(); // nobody else left
  });

  it("logs out all other devices", async () => {
    const table = routes([THIS, PHONE, OLD]);
    table["POST /api/auth/sessions/revoke-others"] = () => {
      table["GET /api/auth/sessions"] = { body: [THIS] };
      return { body: { revoked: 2 } };
    };
    const { callsTo } = mockFetch(table);
    const user = renderApp("/settings");

    const section = await screen.findByRole("region", { name: "Devices & sessions" });
    await within(section).findAllByRole("listitem");
    await user.click(within(section).getByRole("button", { name: "Log out all other devices" }));

    await waitFor(() => expect(within(section).getAllByRole("listitem")).toHaveLength(1));
    expect(callsTo("POST /api/auth/sessions/revoke-others")).toHaveLength(1);
    expect(within(section).getByRole("status")).toHaveTextContent("Logged out 2 other devices.");
    expect(within(section).getByText("This device")).toBeInTheDocument();
  });

  it("shows the server's message when a revoke fails and reloads the list", async () => {
    const table = routes([THIS, PHONE]);
    table["POST /api/auth/sessions/2/revoke"] = () => {
      table["GET /api/auth/sessions"] = { body: [THIS] }; // it was already gone
      return { status: 404, body: { detail: "Session not found or already logged out" } };
    };
    mockFetch(table);
    const user = renderApp("/settings");

    const section = await screen.findByRole("region", { name: "Devices & sessions" });
    await user.click(await within(section).findByRole("button", { name: "Revoke Chrome on Android" }));
    expect(await within(section).findByRole("alert")).toHaveTextContent("Session not found or already logged out");
    await waitFor(() => expect(within(section).getAllByRole("listitem")).toHaveLength(1));
  });

  it("is reachable from the sidebar without a 'coming later' badge", async () => {
    mockFetch(routes([THIS]));
    const user = renderApp("/overview");
    const nav = await screen.findByRole("navigation", { name: "Village pages" });
    await user.click(within(nav).getByRole("link", { name: "Settings" })); // exact name: no "M12" badge
    expect(await screen.findByRole("region", { name: "Devices & sessions" })).toBeInTheDocument();
  });
});

describe("Settings → Show upcoming features (DEV-UX-02)", () => {
  it("is off by default; switching it on saves it and shows the upcoming pages in the sidebar", async () => {
    const all = routes([THIS]);
    all["GET /api/preferences"] = { body: { show_upcoming: false } };
    all["PUT /api/preferences"] = { body: { show_upcoming: true } };
    const { callsTo } = mockFetch(all);
    const user = renderApp("/settings");
    const section = await screen.findByRole("region", { name: "Interface" });
    const box = within(section).getByRole("checkbox", { name: /Show upcoming features/ });
    await waitFor(() => expect(callsTo("GET /api/preferences").length).toBeGreaterThan(0));
    expect(box).not.toBeChecked();
    const nav = screen.getByRole("navigation", { name: "Village pages" });
    expect(within(nav).queryByRole("link", { name: /^AI Model Settings/ })).not.toBeInTheDocument();
    await user.click(box);
    await waitFor(() => expect(box).toBeChecked());
    expect(callsTo("PUT /api/preferences")[0]?.json).toEqual({ show_upcoming: true });
    expect(within(nav).getByRole("link", { name: /^AI Model Settings\s*M7$/ })).toBeInTheDocument();
    expect(ALL_PAGES.filter((page) => !isBuilt(page)).length).toBeGreaterThan(0);
  });
});

describe("Settings → Daily brief (DEV-M9-A)", () => {
  it("shows the time and saves a new one; switching it off disables the time", async () => {
    const all = routes([THIS]);
    all["GET /api/preferences"] = { body: { show_upcoming: false, brief_on: true, brief_time: "08:00" } };
    all["PUT /api/preferences"] = (init) => ({ body: { show_upcoming: false, brief_on: true, brief_time: "08:00", ...(JSON.parse(String(init?.body)) as object) } });
    const { callsTo } = mockFetch(all);
    const user = renderApp("/settings");
    const section = await screen.findByRole("region", { name: "Daily brief" });
    const time = within(section).getByLabelText(/^Time/);
    await waitFor(() => expect(time).toHaveValue("08:00"));
    expect(within(section).getByRole("button", { name: "Save time" })).toBeDisabled(); // unchanged
    await user.clear(time);
    await user.type(time, "21:30");
    await user.click(within(section).getByRole("button", { name: "Save time" }));
    expect(await within(section).findByRole("status")).toHaveTextContent("Saved: the brief comes at 21:30.");
    expect(callsTo("PUT /api/preferences")[0]?.json).toEqual({ brief_time: "21:30" });
    await user.click(within(section).getByRole("checkbox", { name: "Post the daily brief" }));
    await waitFor(() => expect(time).toBeDisabled());
    expect(callsTo("PUT /api/preferences")[1]?.json).toEqual({ brief_on: false });
  });
});

describe("Settings → Feedback & feature ideas (DEV-M9-C)", () => {
  it("saves an idea and links the Markdown export", async () => {
    const all = routes([THIS]);
    all["POST /api/feedback/ideas"] = { status: 201, body: { id: 3, text: "weekly summary", created_at: "2026-12-01T00:00:00Z" } };
    const { callsTo } = mockFetch(all);
    const user = renderApp("/settings");
    const section = await screen.findByRole("region", { name: "Feedback and ideas" });
    await user.type(within(section).getByLabelText("New feature idea"), "weekly summary");
    await user.click(within(section).getByRole("button", { name: "Save idea" }));
    expect(await within(section).findByRole("status")).toHaveTextContent("Idea #3 saved.");
    expect(callsTo("POST /api/feedback/ideas")[0]?.json).toEqual({ text: "weekly summary" });
    const link = within(section).getByRole("link", { name: /Export feedback \+ feature ideas \(\.md\)/ });
    expect(link).toHaveAttribute("href", "/api/feedback/export.md");
    expect(link).toHaveAttribute("download");
  });
});
