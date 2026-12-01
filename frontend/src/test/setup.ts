import "@testing-library/jest-dom/vitest";
import { cleanup, configure } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";

import { resetReachability } from "../api";
import { resetBrain } from "../brain";
import { resetLive } from "../live";
import { resetPreferences } from "../prefs";
import { MockEventSource } from "./helpers";

// Most pages are code-split (React.lazy, App.tsx): the first visit to a page imports its module,
// which Vite transforms on demand — slow on a loaded runner. findBy*/waitFor may wait up to 3 s.
configure({ asyncUtilTimeout: 3000 });

// jsdom has no EventSource. Every test gets a mock one that opens by itself (like a village that
// is up), so pages are "live" and ask nothing on a timer; a test drives it with
// MockEventSource.hint("tasks"), .fail() and .autoOpen = false.
beforeEach(() => {
  MockEventSource.reset();
  vi.stubGlobal("EventSource", MockEventSource);
  resetLive();
  resetBrain();
  resetPreferences();
  resetReachability();
});

afterEach(() => {
  cleanup();
  resetLive();
});
