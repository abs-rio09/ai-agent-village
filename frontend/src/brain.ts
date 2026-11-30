// Which brain answers open questions in chat — Demo or Ollama (D-AI-01 revised, DEV-UI-02).
//
// One small module-level store, the single source for the header pill and the chip under the chat
// input. It is loaded once from GET /api/ai/settings; Settings → AI brain publishes every change
// into it, so both update at once. (The choice lives in app_meta, which the live stream does not
// carry: another tab or device sees a change on its next load or reconnect.)

import { useEffect, useSyncExternalStore } from "react";

import { api, type AiSettings, type BrainChoice } from "./api";

export interface ActiveBrain {
  brain: BrainChoice;
  model: string | null;
}

let current: ActiveBrain | null = null;
let loading: Promise<void> | null = null;
const listeners = new Set<() => void>();

function set(value: ActiveBrain): void {
  if (current && current.brain === value.brain && current.model === value.model) return;
  current = value;
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Settings → AI brain calls this with every settings answer it gets. */
export function publishBrain(settings: AiSettings): void {
  set({ brain: settings.brain, model: settings.ollama.model });
}

/** Ask the server again (once at a time). Failures keep what is shown. */
export function refreshBrain(): Promise<void> {
  loading ??= api
    .aiSettings()
    .then(publishBrain)
    .catch(() => undefined)
    .finally(() => {
      loading = null;
    });
  return loading;
}

/** The active brain, or null until it is known. Loads it on first use. */
export function useActiveBrain(): ActiveBrain | null {
  const value = useSyncExternalStore(subscribe, () => current);
  useEffect(() => {
    if (current === null) void refreshBrain();
  }, []);
  return value;
}

/** Tests: forget the loaded value. */
export function resetBrain(): void {
  current = null;
  loading = null;
  listeners.clear();
}
