import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";

import { resetLive } from "../live";
import { MockEventSource } from "./helpers";

// jsdom has no EventSource. Every test gets a mock one that opens by itself (like a village that
// is up), so pages are "live" and ask nothing on a timer; a test drives it with
// MockEventSource.hint("tasks"), .fail() and .autoOpen = false.
beforeEach(() => {
  MockEventSource.reset();
  vi.stubGlobal("EventSource", MockEventSource);
  resetLive();
});

afterEach(() => {
  cleanup();
  resetLive();
});
