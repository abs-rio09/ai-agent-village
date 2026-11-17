// How many approval requests wait for the Chairman — the badge in the navigation.
//
// One small module-level store: the shell keeps it fresh through the live stream and the
// Approval Center refreshes it right after a decision, so the badge never lags behind the page.

import { useSyncExternalStore } from "react";

import { api } from "./api";
import { useLive } from "./live";

const APPROVAL_TOPICS = ["approvals"] as const;

let pending = 0;
const listeners = new Set<() => void>();

function publish(value: number): void {
  if (value === pending) return;
  pending = value;
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Ask the server again. A failed request keeps the last known number. */
export async function refreshPendingApprovals(): Promise<void> {
  try {
    publish((await api.pendingApprovalCount()).pending);
  } catch {
    // offline or logged out: the header's connection indicator and the session layer say so
  }
}

/** For tests: forget what an earlier test saw. */
export function resetPendingApprovals(): void {
  publish(0);
}

/** The number of pending approvals. Live (D-UI-01): asked again on every hint about approvals,
    when the app becomes visible again, and — only while the stream is down — every 30 s. */
export function usePendingApprovals(): number {
  useLive(APPROVAL_TOPICS, refreshPendingApprovals);
  return useSyncExternalStore(subscribe, () => pending);
}
