import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import swSource from "../../public/sw.js?raw";
import { isPrecachable } from "../../scripts/build-sw.mjs";
import App from "../App";
import type { Agent } from "../api";
import { EVENTS_URL, FALLBACK_POLL_MS, RETRY_MS, resetLive, subscribeLive, useLive, useLiveStatus, type LiveTopic } from "../live";
import Approvals from "../pages/Approvals";
import { SessionProvider } from "../session";
import {
  ACTIVITY_ROUTE,
  AGENT_OPTIONS,
  AGENT_TEMPLATES,
  CENTRAL_MANAGER,
  HEALTH,
  MINA,
  MockEventSource,
  STATS,
  STUDY_FULL,
  USER,
  VILLAGE,
  makeApproval,
  makeTree,
  mockFetch,
} from "./helpers";

// DEV-M5-FIX-01 (decision D-UI-01): one EventSource for the whole app; the server sends hints,
// pages ask again. Timers exist only while the stream is down.

type Routes = Parameters<typeof mockFetch>[0];

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function setVisibility(state: "visible" | "hidden") {
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => state });
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

afterEach(() => {
  vi.useRealTimers();
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "visible" });
  vi.unstubAllGlobals();
});

// ---------------------------------------------------------------- the stream (no React)

describe("live stream", () => {
  it("opens one stream for any number of listeners and closes it with the last one", () => {
    const stopA = subscribeLive(["tasks"], () => undefined);
    const stopB = subscribeLive(["agents"], () => undefined);
    const stopC = subscribeLive([], () => undefined);
    expect(MockEventSource.instances).toHaveLength(1);
    expect(MockEventSource.current.url).toBe(EVENTS_URL);
    expect(EVENTS_URL).toBe("/api/events");
    stopA();
    stopB();
    expect(MockEventSource.active).toHaveLength(1);
    stopC();
    expect(MockEventSource.active).toHaveLength(0);
  });

  it("tells a listener only about its own topics, and ignores anything that is not a hint", () => {
    const tasks = vi.fn();
    const people = vi.fn();
    const everything = vi.fn();
    subscribeLive(["tasks"], tasks);
    subscribeLive(["agents", "org"], people);
    subscribeLive([], everything);
    MockEventSource.current.open();

    MockEventSource.hint("tasks");
    MockEventSource.hint("agents");
    MockEventSource.hint("org");
    MockEventSource.hint("approvals");
    expect([tasks.mock.calls.length, people.mock.calls.length, everything.mock.calls.length]).toEqual([1, 2, 4]);

    MockEventSource.current.send("not json");
    MockEventSource.current.send("{}");
    MockEventSource.current.send('{"topic": "passwords"}');
    MockEventSource.current.send('{"topic": 5}');
    expect([tasks.mock.calls.length, people.mock.calls.length, everything.mock.calls.length]).toEqual([1, 2, 4]);
  });

  it("asks nothing on a timer while the stream is open", () => {
    vi.useFakeTimers();
    const run = vi.fn();
    subscribeLive([], run);
    MockEventSource.current.open();
    vi.advanceTimersByTime(10 * 60_000);
    expect(run).not.toHaveBeenCalled();
    expect(vi.getTimerCount()).toBe(0); // not one timer is left: no polling of any kind
  });

  it("when the stream drops: checks every 30 s, reconnects with a growing delay, and catches up when it is back", () => {
    vi.useFakeTimers();
    expect(FALLBACK_POLL_MS).toBe(30_000);
    expect(RETRY_MS).toEqual([1000, 2000, 5000, 10_000]);
    MockEventSource.autoOpen = false;
    const run = vi.fn();
    subscribeLive(["tasks"], run);
    MockEventSource.current.open();

    // attempt after attempt fails: 1 s, 2 s, 5 s, then every 10 s
    for (const delay of [...RETRY_MS, 10_000, 10_000, 10_000]) {
      const streams = MockEventSource.instances.length;
      MockEventSource.fail();
      expect(MockEventSource.active).toHaveLength(0); // the broken stream is closed, not left to the browser
      vi.advanceTimersByTime(delay - 1);
      expect(MockEventSource.instances).toHaveLength(streams);
      vi.advanceTimersByTime(1);
      expect(MockEventSource.instances).toHaveLength(streams + 1);
      expect(MockEventSource.active).toHaveLength(1);
    }
    // 48 s have passed without a stream: the fallback asked once, at 30 s — not at every attempt
    expect(run).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(9_999);
    MockEventSource.fail(); // (58 s) still down
    vi.advanceTimersByTime(2_001);
    expect(run).toHaveBeenCalledTimes(2); // 60 s: the second fallback check

    vi.advanceTimersByTime(8_000);
    MockEventSource.current.open(); // the village is back
    expect(run).toHaveBeenCalledTimes(3); // one request for whatever was missed
    vi.advanceTimersByTime(10 * 60_000);
    expect(run).toHaveBeenCalledTimes(3); // and the 30 s checks have stopped
    expect(vi.getTimerCount()).toBe(0);

    MockEventSource.fail(); // after a good connection the delay starts at 1 s again
    vi.advanceTimersByTime(1000);
    expect(MockEventSource.active).toHaveLength(1);
  });

  it("closes the stream while the tab is hidden, stops every timer, and asks at once when it is back", () => {
    vi.useFakeTimers();
    const run = vi.fn();
    subscribeLive(["tasks"], run);
    MockEventSource.current.open();
    const first = MockEventSource.current;

    setVisibility("hidden");
    expect(first.closed).toBe(true);
    expect(vi.getTimerCount()).toBe(0);
    vi.advanceTimersByTime(10 * 60_000);
    expect(run).not.toHaveBeenCalled();
    expect(MockEventSource.instances).toHaveLength(1);

    setVisibility("visible");
    expect(run).toHaveBeenCalledTimes(1);
    expect(MockEventSource.active).toHaveLength(1);
    expect(MockEventSource.current).not.toBe(first);

    MockEventSource.fail(); // hidden while it is reconnecting: the retry is dropped too
    setVisibility("hidden");
    expect(vi.getTimerCount()).toBe(0);
    vi.advanceTimersByTime(10 * 60_000);
    expect(MockEventSource.active).toHaveLength(0);
  });

  it("does not open a stream for a page that starts hidden", () => {
    Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "hidden" });
    const stop = subscribeLive([], () => undefined);
    expect(MockEventSource.instances).toHaveLength(0);
    setVisibility("visible");
    expect(MockEventSource.active).toHaveLength(1);
    stop();
  });

  it("falls back to 30 s checks in a browser without EventSource", () => {
    vi.useFakeTimers();
    vi.stubGlobal("EventSource", undefined);
    const run = vi.fn();
    const stop = subscribeLive([], run);
    vi.advanceTimersByTime(90_000);
    expect(run).toHaveBeenCalledTimes(3);
    stop();
    expect(vi.getTimerCount()).toBe(0);
  });
});

// ---------------------------------------------------------------- the hook

function Probe({ topics, load, restartKey = "" }: { topics: LiveTopic[]; load: () => Promise<void>; restartKey?: string }) {
  useLive(topics, load, restartKey);
  return <p data-testid="status">{useLiveStatus()}</p>;
}

describe("useLive", () => {
  it("asks at once, on a hint, and at once for a new key", async () => {
    const load = vi.fn(async () => undefined);
    const view = render(<Probe topics={["tasks"]} load={load} />);
    expect(load).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("status")).toHaveTextContent("connecting");
    await waitFor(() => expect(screen.getByTestId("status")).toHaveTextContent("live"));
    expect(load).toHaveBeenCalledTimes(1); // the first open is not a reason to ask twice

    await act(async () => MockEventSource.hint("tasks"));
    expect(load).toHaveBeenCalledTimes(2);
    await act(async () => MockEventSource.hint("agents"));
    expect(load).toHaveBeenCalledTimes(2);

    view.rerender(<Probe topics={["tasks"]} load={load} restartKey="other" />);
    expect(load).toHaveBeenCalledTimes(3);
    expect(MockEventSource.active).toHaveLength(1);
    view.unmount();
    expect(MockEventSource.active).toHaveLength(0);
  });

  it("turns a burst of hints during a request into exactly one more request", async () => {
    let finish: () => void = () => undefined;
    const load = vi.fn(() => new Promise<void>((resolve) => (finish = resolve)));
    render(<Probe topics={[]} load={load} />);
    await waitFor(() => expect(screen.getByTestId("status")).toHaveTextContent("live"));
    expect(load).toHaveBeenCalledTimes(1); // still on its way

    act(() => {
      for (const topic of ["tasks", "activity", "agents", "tasks", "approvals"]) MockEventSource.hint(topic);
    });
    expect(load).toHaveBeenCalledTimes(1); // not five requests side by side
    await act(async () => finish());
    expect(load).toHaveBeenCalledTimes(2); // one more, for the newest state
    await act(async () => finish());
    await pause(30);
    expect(load).toHaveBeenCalledTimes(2);
  });

  it("keeps listening when a request fails", async () => {
    const load = vi.fn(async () => {
      throw new Error("offline");
    });
    render(<Probe topics={["tasks"]} load={load} />);
    await waitFor(() => expect(screen.getByTestId("status")).toHaveTextContent("live"));
    await act(async () => MockEventSource.hint("tasks"));
    expect(load).toHaveBeenCalledTimes(2);
  });
});

// ---------------------------------------------------------------- the pages

const SUMI: Agent = {
  ...MINA,
  id: 3,
  display_name: "Sumi",
  role: "Customer Support Agent",
  template_key: "customer_support",
  runtime_state: "idle",
  activity: "idle",
  current_task_id: null,
};
const SUMI_WAITING: Agent = { ...SUMI, runtime_state: "waiting", activity: "waiting", current_task_id: 28 };
const COUNT = "GET /api/approvals/pending-count";

function appRoutes(agents: Agent[]): Routes {
  return {
    "GET /api/setup/status": { body: { setup_completed: true } },
    "GET /api/auth/me": { body: USER },
    "GET /api/village": { body: VILLAGE },
    "GET /api/health": { body: HEALTH },
    "GET /api/stats/overview": { body: STATS },
    [ACTIVITY_ROUTE]: { body: [] },
    [COUNT]: { body: { pending: 0 } },
    "GET /api/org/tree": { body: makeTree([STUDY_FULL]) },
    "GET /api/agent-templates": { body: AGENT_TEMPLATES },
    "GET /api/agent-options": { body: AGENT_OPTIONS },
    "GET /api/agents": { body: agents },
    "GET /api/tasks?agent_id=1": { body: [] },
    "GET /api/tasks?agent_id=3": { body: [] },
  };
}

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

describe("pages follow the stream", () => {
  it("uses ONE EventSource for the shell and every page, also after navigation", async () => {
    mockFetch(appRoutes([CENTRAL_MANAGER, SUMI]));
    const user = renderApp("/");
    await screen.findByTestId("stat-agents");
    await waitFor(() => expect(screen.getByTestId("live-status")).toHaveTextContent(/^live$/));
    expect(MockEventSource.instances).toHaveLength(1);

    const nav = screen.getByRole("navigation", { name: "Village pages" });
    await user.click(within(nav).getByRole("link", { name: /Agent Management/ }));
    await screen.findByRole("group", { name: "Agents" });
    await user.click(within(nav).getByRole("link", { name: /Interactive Village Map|Village Map/ }));
    await screen.findByRole("heading", { name: "Interactive Village Map" });
    expect(MockEventSource.instances).toHaveLength(1); // the same stream all the way
    expect(MockEventSource.active).toHaveLength(1);
  });

  it("header: Online comes from the open stream; /api/health is asked only while the stream is down", async () => {
    resetLive({ fallbackMs: 60_000, retryMs: [60_000] });
    const routes = appRoutes([CENTRAL_MANAGER, SUMI]);
    const { callsTo } = mockFetch(routes);
    renderApp("/agents"); // a page without a health card of its own
    await screen.findByRole("group", { name: "Agents" });
    const indicator = () => screen.getByTestId("connection");
    await waitFor(() => expect(indicator()).toHaveTextContent("Online"));
    await pause(150);
    const whileLive = callsTo("GET /api/health").length;
    expect(whileLive).toBeLessThanOrEqual(1); // at most the one check before the stream was open

    act(() => MockEventSource.fail()); // the stream drops; the server still answers this very moment
    await waitFor(() => expect(callsTo("GET /api/health")).toHaveLength(whileLive + 1));
    expect(indicator()).toHaveTextContent("Online");

    routes["GET /api/health"] = { status: 502, body: {} }; // now the village is really down
    act(() => subscribeLive([], () => undefined)()); // (a page mounting tries the stream again at once)
    await waitFor(() => expect(MockEventSource.active).toHaveLength(1));
    act(() => MockEventSource.fail()); // the next attempt fails: it does not wait 30 s to say so
    await waitFor(() => expect(indicator()).toHaveTextContent("Offline"));
    expect(callsTo("GET /api/health")).toHaveLength(whileLive + 2);

    routes["GET /api/health"] = { body: HEALTH };
    act(() => subscribeLive([], () => undefined)()); // a page mounting tries the stream again at once
    await waitFor(() => expect(MockEventSource.active).toHaveLength(1));
    act(() => MockEventSource.current.open());
    await waitFor(() => expect(indicator()).toHaveTextContent("Online"));
    const back = callsTo("GET /api/health").length;
    await pause(120);
    expect(callsTo("GET /api/health")).toHaveLength(back);
  });

  it("Agent Management: Sumi's ring turns amber on a hint about tasks, and the approval badge appears", async () => {
    const routes = appRoutes([CENTRAL_MANAGER, SUMI]);
    const { callsTo } = mockFetch(routes);
    renderApp("/agents");
    const list = await screen.findByRole("group", { name: "Agents" });
    const sumi = () => within(list).getByRole("img", { name: /^Sumi/ });
    expect(sumi()).toHaveAttribute("data-status", "idle");
    await pause(120);
    expect(callsTo("GET /api/agents")).toHaveLength(1); // nothing is asked without a hint

    routes["GET /api/agents"] = { body: [CENTRAL_MANAGER, SUMI_WAITING] };
    routes[COUNT] = { body: { pending: 1 } };
    act(() => MockEventSource.hint("tasks"));
    await waitFor(() => expect(sumi()).toHaveAttribute("data-status", "waiting"));
    expect(within(sumi()).getByTestId("robot-task-badge")).toHaveTextContent("28");
    expect(screen.queryByTestId("pending-approvals")).not.toBeInTheDocument(); // "tasks" is not the badge's topic
    act(() => MockEventSource.hint("approvals"));
    const nav = screen.getByRole("navigation", { name: "Village pages" });
    expect(await within(nav).findByTestId("pending-approvals")).toHaveTextContent("1");

    routes["GET /api/agents"] = { body: [CENTRAL_MANAGER, SUMI] }; // the Chairman decided
    routes[COUNT] = { body: { pending: 0 } };
    act(() => MockEventSource.hint("approvals"));
    act(() => MockEventSource.hint("tasks"));
    await waitFor(() => expect(sumi()).toHaveAttribute("data-status", "idle"));
    await waitFor(() => expect(screen.queryByTestId("pending-approvals")).not.toBeInTheDocument());
  });

  it("Agent Profile: the status follows a hint and what is being typed is kept", async () => {
    const routes = appRoutes([CENTRAL_MANAGER, SUMI]);
    const { callsTo } = mockFetch(routes);
    const user = renderApp("/agents/profile?id=3");
    const name = await screen.findByLabelText("Agent name");
    await user.clear(name);
    await user.type(name, "Sumi Akter");
    const robot = () => within(screen.getByRole("main")).getAllByRole("img", { name: /^Sumi/ })[0]!;
    expect(robot()).toHaveAttribute("data-status", "idle");

    routes["GET /api/agents"] = { body: [CENTRAL_MANAGER, SUMI_WAITING] };
    const history = callsTo("GET /api/tasks?agent_id=3").length;
    act(() => MockEventSource.hint("tasks"));
    await waitFor(() => expect(robot()).toHaveAttribute("data-status", "waiting"));
    expect(screen.getByLabelText("Agent name")).toHaveValue("Sumi Akter"); // not thrown away by the refresh
    await waitFor(() => expect(callsTo("GET /api/tasks?agent_id=3")).toHaveLength(history + 1)); // its task history too
  });

  it("Approval Center: a new request appears on a hint, without a timer", async () => {
    const PENDING = "GET /api/approvals?status=PENDING";
    const routes: Routes = { [PENDING]: { body: [] }, [COUNT]: { body: { pending: 0 } } };
    const { callsTo } = mockFetch(routes);
    render(
      <MemoryRouter initialEntries={["/approvals"]}>
        <Routes>
          <Route path="/approvals" element={<Approvals timezone="Asia/Dhaka" />} />
        </Routes>
      </MemoryRouter>,
    );
    await waitFor(() => expect(callsTo(PENDING)).toHaveLength(1));
    await pause(120);
    expect(callsTo(PENDING)).toHaveLength(1);

    routes[PENDING] = { body: [makeApproval()] };
    act(() => MockEventSource.hint("tasks")); // not its topic
    await pause(40);
    expect(callsTo(PENDING)).toHaveLength(1);
    act(() => MockEventSource.hint("approvals"));
    await waitFor(() => expect(callsTo(PENDING)).toHaveLength(2));
    expect(await screen.findAllByRole("button", { name: /Approve/ })).not.toHaveLength(0);
  });
});

// ---------------------------------------------------------------- service worker

describe("service worker and the stream", () => {
  it("never handles or caches /api/events", () => {
    const handlers: Record<string, (event: unknown) => void> = {};
    const self = { location: { origin: "http://127.0.0.1:8000" }, addEventListener: (type: string, handler: (event: unknown) => void) => (handlers[type] = handler) };
    new Function("self", "caches", "fetch", swSource)(self, {}, vi.fn());
    for (const mode of ["cors", "no-cors", "same-origin", "navigate"]) {
      const event = { request: { method: "GET", url: "http://127.0.0.1:8000/api/events", mode }, respondWith: vi.fn(), waitUntil: vi.fn() };
      handlers.fetch!(event);
      expect(event.respondWith).not.toHaveBeenCalled(); // the browser's own request, straight to the server
    }
    expect(isPrecachable("/api/events")).toBe(false);
  });
});
