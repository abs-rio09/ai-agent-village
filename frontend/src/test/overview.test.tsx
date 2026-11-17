import { act, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { ActivityEvent, OverviewStats } from "../api";
import Overview, { timeAgo } from "../pages/Overview";
import { resetLive } from "../live";
import { ACTIVITY_ROUTE, HEALTH, MockEventSource, VILLAGE, mockFetch } from "./helpers";

const STATS_ROUTE = "GET /api/stats/overview";
const BUSY: OverviewStats = {
  upazilas: 6, unions: 30, wards: 270, offices: 271, ward_offices: 270, agents: 7, active_agents: 5,
  running_tasks: 2, completed_tasks: 41, failed_tasks: 3, pending_approvals: 1,
};
const EMPTY: OverviewStats = {
  upazilas: 0, unions: 0, wards: 0, offices: 1, ward_offices: 0, agents: 1, active_agents: 1,
  running_tasks: 0, completed_tasks: 0, failed_tasks: 0, pending_approvals: 0,
};

function event(overrides: Partial<ActivityEvent>): ActivityEvent {
  return {
    id: "task:5:succeeded",
    time: new Date(Date.now() - 5 * 60_000).toISOString(),
    source: "task",
    action: "task.succeeded",
    actor: "Mina",
    agent_id: 2,
    task_id: 5,
    text: "Task #5 “help me prepare for my exam” succeeded.",
    link: "/tasks?id=5",
    tone: "good",
    ...overrides,
  };
}

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function renderOverview() {
  render(
    <MemoryRouter>
      <Overview village={VILLAGE} />
    </MemoryRouter>,
  );
}

function setVisibility(state: "visible" | "hidden") {
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => state });
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

afterEach(() => {
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "visible" });
  vi.unstubAllGlobals();
});

describe("Village Overview", () => {
  it("shows every count of SPEC §13 from the backend, each linked to its page", async () => {
    mockFetch({ [STATS_ROUTE]: { body: BUSY }, [ACTIVITY_ROUTE]: { body: [] }, "GET /api/health": { body: HEALTH } });
    renderOverview();

    const expected: Array<[string, string, string, string]> = [
      ["upazilas", "Upazilas", "6", "/upazilas"],
      ["unions", "Unions", "30", "/unions"],
      ["wards", "Wards", "270", "/wards"],
      ["offices", "Offices", "271", "/wards"],
      ["agents", "Agents", "7", "/agents"],
      ["active_agents", "Active agents", "5", "/agents"],
      ["running_tasks", "Running tasks", "2", "/tasks"],
      ["pending_approvals", "Pending approvals", "1", "/approvals"],
      ["completed_tasks", "Completed tasks", "41", "/tasks"],
      ["failed_tasks", "Failed tasks", "3", "/tasks"],
    ];
    await waitFor(() => expect(screen.getByTestId("stat-upazilas")).toHaveTextContent("6"));
    for (const [key, label, value, href] of expected) {
      expect(screen.getByTestId(`stat-${key}`)).toHaveTextContent(new RegExp(`^${value}$`));
      expect(screen.getByRole("link", { name: `${label}: ${value}` })).toHaveAttribute("href", href);
    }
    expect(screen.getAllByTestId(/^stat-/)).toHaveLength(10); // exactly the ten numbers — nothing extra is invented
    expect(screen.getByText("270 ward offices + Central Administration")).toBeInTheDocument();
    expect(screen.getByText("waiting for your decision")).toBeInTheDocument();
    for (const group of ["Structure", "Agents", "Work"]) expect(screen.getByRole("region", { name: group })).toBeInTheDocument();
    expect(screen.getByTestId("overview-updated")).toHaveTextContent(/^live · updated /);
    expect(screen.queryByRole("region", { name: "Start here" })).not.toBeInTheDocument();
  });

  it("shows zeros, the start-here steps and an empty feed for an empty village", async () => {
    mockFetch({ [STATS_ROUTE]: { body: EMPTY }, [ACTIVITY_ROUTE]: { body: [] }, "GET /api/health": { body: HEALTH } });
    renderOverview();

    await waitFor(() => expect(screen.getByTestId("stat-upazilas")).toHaveTextContent("0"));
    for (const key of ["unions", "wards", "running_tasks", "pending_approvals", "completed_tasks", "failed_tasks"]) {
      expect(screen.getByTestId(`stat-${key}`)).toHaveTextContent(/^0$/);
    }
    expect(screen.getByText("nothing waits for you")).toBeInTheDocument();
    const start = screen.getByRole("region", { name: "Start here" });
    expect(start).toHaveTextContent("Your village is still empty");
    expect(within(start).getByRole("link", { name: "Create Upazilas" })).toHaveAttribute("href", "/upazilas");
    expect(within(start).getByRole("link", { name: "Add an agent" })).toHaveAttribute("href", "/agents/new");
    expect(within(start).getByRole("link", { name: "Send a request" })).toHaveAttribute("href", "/tasks");
    const feed = screen.getByRole("region", { name: "Recent activity" });
    expect(await within(feed).findByTestId("activity-empty")).toHaveTextContent("Nothing has happened yet.");
    expect(within(feed).queryByRole("listitem")).not.toBeInTheDocument();
  });

  it("lists recent activity with actor, time and a link to the details", async () => {
    const events = [
      event({ id: "audit:9", source: "audit", action: "approval.created", actor: "Sumi", text: "'Sumi' asks for approval: Send a message to customer", link: "/approvals?id=4", tone: "warn", time: new Date(Date.now() - 20_000).toISOString() }),
      event({}),
      event({ id: "audit:3", source: "audit", action: "auth.login", actor: "Chairman (chairman)", text: "Logged in from Chrome on Linux.", link: null, tone: "muted", task_id: null, time: new Date(Date.now() - 3 * 3_600_000).toISOString() }),
    ];
    mockFetch({ [STATS_ROUTE]: { body: BUSY }, [ACTIVITY_ROUTE]: { body: events }, "GET /api/health": { body: HEALTH } });
    renderOverview();

    const feed = screen.getByRole("region", { name: "Recent activity" });
    const items = await within(feed).findAllByRole("listitem");
    expect(items).toHaveLength(3);
    expect(items[0]).toHaveTextContent("'Sumi' asks for approval: Send a message to customer");
    expect(items[0]).toHaveTextContent("Sumi · approval.created");
    expect(items[0]).toHaveTextContent("just now");
    expect(within(items[0]!).getByRole("link")).toHaveAttribute("href", "/approvals?id=4");
    expect(within(items[1]!).getByRole("link")).toHaveAttribute("href", "/tasks?id=5");
    expect(items[1]).toHaveTextContent("5 min ago");
    expect(items[2]).toHaveTextContent("3 h ago");
    expect(within(items[2]!).queryByRole("link")).not.toBeInTheDocument(); // no link target, no link
    expect(within(feed).queryByTestId("activity-empty")).not.toBeInTheDocument();
  });

  it("says so when the feed cannot be loaded, and keeps the numbers", async () => {
    mockFetch({ [STATS_ROUTE]: { body: BUSY }, [ACTIVITY_ROUTE]: { status: 500, body: { detail: "feed exploded" } }, "GET /api/health": { body: HEALTH } });
    renderOverview();
    const feed = screen.getByRole("region", { name: "Recent activity" });
    expect(await within(feed).findByRole("alert")).toHaveTextContent("feed exploded");
    expect(screen.getByTestId("stat-agents")).toHaveTextContent("7");
  });

  it("shows the new numbers the moment the server hints, and asks nothing on a timer", async () => {
    const routes: Parameters<typeof mockFetch>[0] = {
      [STATS_ROUTE]: { body: EMPTY },
      [ACTIVITY_ROUTE]: { body: [] },
      "GET /api/health": { body: HEALTH },
    };
    const { callsTo } = mockFetch(routes);
    renderOverview();

    await waitFor(() => expect(screen.getByTestId("stat-agents")).toHaveTextContent("1"));
    await waitFor(() => expect(screen.getByTestId("live-status")).toHaveTextContent(/^live$/));
    await pause(150);
    expect(callsTo(STATS_ROUTE)).toHaveLength(1); // no hint: no request

    routes[STATS_ROUTE] = { body: { ...EMPTY, upazilas: 1, agents: 2, active_agents: 2, completed_tasks: 2, pending_approvals: 1 } };
    routes[ACTIVITY_ROUTE] = { body: [event({})] };
    act(() => MockEventSource.hint("approvals"));
    await waitFor(() => expect(screen.getByTestId("stat-pending_approvals")).toHaveTextContent("1")); // no reload needed
    expect(screen.getByTestId("stat-agents")).toHaveTextContent("2");
    expect(screen.getByTestId("stat-completed_tasks")).toHaveTextContent("2");
    expect(await screen.findByText("Task #5 “help me prepare for my exam” succeeded.")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Start here" })).not.toBeInTheDocument();
    expect(callsTo(STATS_ROUTE)).toHaveLength(2);
    expect(callsTo(ACTIVITY_ROUTE)).toHaveLength(2);

    for (const topic of ["tasks", "agents", "org", "activity"]) {
      const before = callsTo(STATS_ROUTE).length;
      act(() => MockEventSource.hint(topic));
      await waitFor(() => expect(callsTo(STATS_ROUTE).length).toBe(before + 1)); // every topic is on this page
    }
  });

  it("closes the stream while the page is hidden and asks at once when it is back", async () => {
    const { callsTo } = mockFetch({ [STATS_ROUTE]: { body: EMPTY }, [ACTIVITY_ROUTE]: { body: [] }, "GET /api/health": { body: HEALTH } });
    renderOverview();
    await waitFor(() => expect(screen.getByTestId("live-status")).toHaveTextContent(/^live$/));
    const first = MockEventSource.current;

    setVisibility("hidden");
    expect(first.closed).toBe(true);
    expect(MockEventSource.active).toHaveLength(0);
    expect(screen.getByTestId("live-status")).toHaveTextContent("paused");
    const asked = callsTo(STATS_ROUTE).length;
    await pause(150);
    expect(callsTo(STATS_ROUTE)).toHaveLength(asked); // hidden: no request at all

    setVisibility("visible");
    await waitFor(() => expect(callsTo(STATS_ROUTE)).toHaveLength(asked + 1)); // back: asks at once
    expect(MockEventSource.active).toHaveLength(1);
    expect(MockEventSource.current).not.toBe(first);
    await waitFor(() => expect(screen.getByTestId("live-status")).toHaveTextContent(/^live$/));
  });

  it("keeps the indicator truthful: reconnecting while the stream is down, with 30 s checks, live again after", async () => {
    resetLive({ fallbackMs: 40, retryMs: [400] }); // short timers for the test; the real ones are 30 s and 1–30 s
    MockEventSource.autoOpen = false;
    const routes: Parameters<typeof mockFetch>[0] = {
      [STATS_ROUTE]: { body: EMPTY },
      [ACTIVITY_ROUTE]: { body: [] },
      "GET /api/health": { body: HEALTH },
    };
    const { callsTo } = mockFetch(routes);
    renderOverview();
    await waitFor(() => expect(screen.getByTestId("stat-agents")).toHaveTextContent("1"));
    expect(screen.getByTestId("live-status")).toHaveTextContent("connecting…");

    act(() => MockEventSource.fail()); // the village is restarting
    expect(screen.getByTestId("live-status")).toHaveTextContent("reconnecting… checking every 30 s");
    expect(screen.getByTestId("live-status")).not.toHaveTextContent(/^live/);
    routes[STATS_ROUTE] = { body: { ...EMPTY, agents: 2 } };
    await waitFor(() => expect(screen.getByTestId("stat-agents")).toHaveTextContent("2")); // the fallback check
    await waitFor(() => expect(callsTo(STATS_ROUTE).length).toBeGreaterThanOrEqual(3)); // …and it keeps checking

    await waitFor(() => expect(MockEventSource.active).toHaveLength(1)); // it tried again
    routes[STATS_ROUTE] = { body: { ...EMPTY, agents: 3 } };
    act(() => MockEventSource.current.open());
    expect(screen.getByTestId("live-status")).toHaveTextContent(/^live$/);
    await waitFor(() => expect(screen.getByTestId("stat-agents")).toHaveTextContent("3")); // what was missed
    const settled = callsTo(STATS_ROUTE).length;
    await pause(200);
    expect(callsTo(STATS_ROUTE)).toHaveLength(settled); // live again: the fallback checks have stopped
  });

  it("formats relative times", () => {
    const now = new Date("2026-11-16T12:00:00Z");
    expect(timeAgo("2026-11-16T11:59:40Z", now, "Asia/Dhaka")).toBe("just now");
    expect(timeAgo("2026-11-16T11:58:00Z", now, "Asia/Dhaka")).toBe("2 min ago");
    expect(timeAgo("2026-11-16T07:00:00Z", now, "Asia/Dhaka")).toBe("5 h ago");
    expect(timeAgo("2026-11-10T07:00:00Z", now, "Asia/Dhaka")).toMatch(/10/);
  });
});
