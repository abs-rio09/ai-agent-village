// The owner's interface preferences (DEV-UX-02): GET/PUT /api/preferences. One small store, like
// brain.ts: loaded once, and Settings publishes every change so the sidebar follows at once.
// Until it is loaded (or when loading fails) the defaults apply: upcoming features hidden.

import { useEffect, useSyncExternalStore } from "react";

import { api, type Preferences } from "./api";

export const DEFAULT_PREFERENCES: Preferences = { show_upcoming: false, brief_on: true, brief_time: "08:00" };

let current: Preferences | null = null;
let loading: Promise<void> | null = null;
const listeners = new Set<() => void>();

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Settings calls this with every answer it gets. */
export function publishPreferences(value: Preferences): void {
  current = value;
  listeners.forEach((listener) => listener());
}

export function refreshPreferences(): Promise<void> {
  loading ??= api
    .preferences()
    .then(publishPreferences)
    .catch(() => undefined)
    .finally(() => {
      loading = null;
    });
  return loading;
}

/** The preferences (the defaults until they are loaded). */
export function usePreferences(): Preferences {
  const value = useSyncExternalStore(subscribe, () => current);
  useEffect(() => {
    if (current === null) void refreshPreferences();
  }, []);
  return value ?? DEFAULT_PREFERENCES;
}

/** Tests: forget the loaded value. */
export function resetPreferences(): void {
  current = null;
  loading = null;
  listeners.clear();
}
