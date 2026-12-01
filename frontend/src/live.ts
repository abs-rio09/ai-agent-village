// Live updates (decision D-UI-01): ONE EventSource on GET /api/events for the whole app.
//
// The server sends hints only — {"topic": "tasks"} — never data. A page says which topics it
// shows (useLive) and asks the normal API again when one of them is hinted.
//
//   - The stream is open only while the app is visible and at least one page listens. A hidden
//     tab closes it (a browser allows few open connections per site) and opens it again when it
//     is visible — and every page asks again at that moment.
//   - If the stream drops it is opened again with a growing delay. Until it is back, every page
//     asks again every 30 seconds; when it is back, once more, to catch what was missed.
//   - There is no other timer: while the stream is open, nothing is asked without a hint.

import { useEffect, useRef, useSyncExternalStore } from "react";

export type LiveTopic = "tasks" | "approvals" | "agents" | "org" | "activity" | "documents" | "chat" | "schedules";
/** idle: not wanted (hidden, or no page listens). unsupported: a browser without EventSource. */
export type LiveStatus = "idle" | "connecting" | "live" | "reconnecting" | "unsupported";

/** The words of a "live" indicator. "live" is shown only while the stream is really open. */
export const LIVE_TEXT: Record<LiveStatus, string> = {
  live: "live",
  connecting: "connecting…",
  reconnecting: "reconnecting… checking every 30 s",
  unsupported: "checking every 30 s",
  idle: "paused",
};

export const EVENTS_URL = "/api/events";
export const FALLBACK_POLL_MS = 30_000;
/** Delay before the 1st, 2nd, … attempt to open the stream again; the last one repeats, so a
    village that comes back is live again within 10 s. */
export const RETRY_MS = [1000, 2000, 5000, 10_000];

const TOPICS: readonly string[] = ["tasks", "approvals", "agents", "org", "activity", "documents", "chat", "schedules"];

interface Subscriber {
  topics: ReadonlySet<string>;
  run: () => void;
}

const subscribers = new Set<Subscriber>();
const statusListeners = new Set<() => void>();
let status: LiveStatus = "idle";
let source: EventSource | null = null;
let failures = 0;
let retryTimer: number | undefined;
let fallbackTimer: number | undefined;
let fallbackMs = FALLBACK_POLL_MS;
let retryMs: readonly number[] = RETRY_MS;

function setStatus(next: LiveStatus): void {
  if (next === status) return;
  status = next;
  statusListeners.forEach((listener) => listener());
}

function notify(topic: string | null): void {
  // a copy: a page may unsubscribe while it is being told
  for (const subscriber of [...subscribers]) {
    if (topic === null || subscriber.topics.has(topic)) subscriber.run();
  }
}

function visible(): boolean {
  return document.visibilityState === "visible";
}

function stopTimers(): void {
  if (retryTimer !== undefined) window.clearTimeout(retryTimer);
  if (fallbackTimer !== undefined) window.clearInterval(fallbackTimer);
  retryTimer = undefined;
  fallbackTimer = undefined;
}

function startFallback(): void {
  if (fallbackTimer === undefined) fallbackTimer = window.setInterval(() => notify(null), fallbackMs);
}

function close(): void {
  stopTimers();
  if (source !== null) source.close();
  source = null;
  failures = 0;
  setStatus("idle");
}

function open(): void {
  if (source !== null) return;
  if (retryTimer !== undefined) window.clearTimeout(retryTimer);
  retryTimer = undefined;
  if (typeof EventSource === "undefined") {
    setStatus("unsupported");
    startFallback();
    return;
  }
  setStatus(failures > 0 ? "reconnecting" : "connecting");
  startFallback(); // only fires if the stream is not open within 30 s
  const stream = new EventSource(EVENTS_URL);
  source = stream;
  stream.onopen = () => {
    if (source !== stream) return;
    const missed = failures > 0;
    failures = 0;
    if (fallbackTimer !== undefined) window.clearInterval(fallbackTimer);
    fallbackTimer = undefined;
    setStatus("live");
    if (missed) notify(null); // whatever changed while the stream was down
  };
  stream.onmessage = (event) => {
    if (source !== stream) return;
    try {
      const topic: unknown = (JSON.parse(String(event.data)) as { topic?: unknown }).topic;
      if (typeof topic === "string" && TOPICS.includes(topic)) notify(topic);
    } catch {
      // not a hint: ignore it
    }
  };
  stream.onerror = () => {
    if (source !== stream) return;
    // Take over from the browser's own retry: it gives up for good on an HTTP error (503 when
    // too many streams are open, 502 from a proxy while the village restarts).
    stream.close();
    source = null;
    failures += 1;
    setStatus("reconnecting");
    statusListeners.forEach((listener) => listener()); // also for the 2nd, 3rd … failure in a row
    startFallback();
    retryTimer = window.setTimeout(open, retryMs[Math.min(failures, retryMs.length) - 1]);
  };
}

function onVisibility(): void {
  if (subscribers.size === 0) return;
  if (visible()) {
    notify(null); // back in front: ask at once, do not wait for the next hint
    open();
  } else {
    close(); // hidden: no stream, no timer, no request
  }
}

/** Listen for hints. `topics` empty = every topic. Returns the function that stops listening. */
export function subscribeLive(topics: readonly LiveTopic[], run: () => void): () => void {
  const subscriber: Subscriber = { topics: new Set<string>(topics.length > 0 ? topics : TOPICS), run };
  if (subscribers.size === 0) document.addEventListener("visibilitychange", onVisibility);
  subscribers.add(subscriber);
  if (visible()) open();
  return () => {
    subscribers.delete(subscriber);
    if (subscribers.size === 0) {
      document.removeEventListener("visibilitychange", onVisibility);
      close();
    }
  };
}

function subscribeStatus(listener: () => void): () => void {
  statusListeners.add(listener);
  return () => statusListeners.delete(listener);
}

/** The state of the stream, for the "live" indicator. It is "live" only while the stream is open. */
export function useLiveStatus(): LiveStatus {
  return useSyncExternalStore(subscribeStatus, () => status);
}

/** How many attempts to open the stream have failed in a row (0 while it is open or not wanted). */
export function useLiveFailures(): number {
  return useSyncExternalStore(subscribeStatus, () => failures);
}

/**
 * Keep a page fresh: `refetch` runs now, again whenever one of `topics` is hinted, when the tab
 * becomes visible again, and — only while the stream is down — every 30 seconds. A new
 * `restartKey` (another map level, another filter) runs it at once.
 *
 * Hints that arrive while a request is on its way cause exactly one more request after it, so a
 * burst never piles up and the last change is never missed.
 */
export function useLive(topics: readonly LiveTopic[], refetch: () => void | Promise<void>, restartKey: string | number = ""): void {
  const latest = useRef(refetch);
  latest.current = refetch;
  const topicKey = topics.join(",");
  useEffect(() => {
    let stopped = false;
    let running = false;
    let again = false;
    async function run(): Promise<void> {
      if (stopped) return;
      if (running) {
        again = true;
        return;
      }
      running = true;
      try {
        await latest.current();
      } catch {
        // a page shows its own errors
      } finally {
        running = false;
        if (again) {
          again = false;
          void run();
        }
      }
    }
    void run();
    const unsubscribe = subscribeLive((topicKey ? topicKey.split(",") : []) as LiveTopic[], () => void run());
    return () => {
      stopped = true;
      unsubscribe();
    };
  }, [topicKey, restartKey]);
}

/** For tests: shorter timers, and forget what an earlier test left behind. */
export function resetLive(options: { fallbackMs?: number; retryMs?: readonly number[] } = {}): void {
  subscribers.clear();
  document.removeEventListener("visibilitychange", onVisibility);
  close();
  fallbackMs = options.fallbackMs ?? FALLBACK_POLL_MS;
  retryMs = options.retryMs ?? RETRY_MS;
}
