// Reminder alerts (DEV-TASK-02). When a reminder fires on the server (its due time came), every
// open village page shows a toast with Done / Snooze 10 min, and — if the owner allowed it — a
// browser notification. The list comes from GET /api/tasks/reminders and follows the "tasks"
// live hint (D-UI-01); no timer of its own.
//
// Each firing is shown once per browser: it is keyed by task id + reminded_at in localStorage, so
// a reload does not repeat it, and a snoozed reminder that fires again shows again.

import { AlarmClock, BellRing, X } from "lucide-react";
import { useCallback, useState } from "react";

import { api, errorMessage, type FiredReminder } from "../api";
import { useLive } from "../live";
import { formatTime } from "./agents";
import { Button } from "./ui";

const SEEN_KEY = "village.reminders.seen";
const ASKED_KEY = "village.notifications.asked";
const SEEN_MAX = 200;

const keyOf = (reminder: FiredReminder) => `${reminder.id}@${reminder.reminded_at}`;

function readSeen(): string[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(SEEN_KEY) ?? "[]");
    return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
  } catch {
    return [];
  }
}

function remember(keys: string[]): void {
  try {
    localStorage.setItem(SEEN_KEY, JSON.stringify([...readSeen(), ...keys].slice(-SEEN_MAX)));
  } catch {
    // private mode / full storage: the toast may show again after a reload, nothing worse
  }
}

function canNotify(): boolean {
  return typeof window !== "undefined" && "Notification" in window;
}

function notify(reminder: FiredReminder): void {
  if (!canNotify() || Notification.permission !== "granted") return;
  try {
    // the tag lets the browser show one notification per firing even with several tabs open
    new Notification("⏰ Reminder", { body: reminder.title, tag: `village-reminder-${keyOf(reminder)}` });
  } catch {
    // some browsers allow notifications only from a service worker; the toast is still shown
  }
}

export function ReminderAlerts({ timezone }: { timezone?: string }) {
  const [alerts, setAlerts] = useState<FiredReminder[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [askable, setAskable] = useState(() => canNotify() && Notification.permission === "default" && !localStorage.getItem(ASKED_KEY));

  const load = useCallback(async () => {
    let fired: FiredReminder[];
    try {
      fired = await api.firedReminders();
    } catch {
      return; // offline or logged out: the page shows that itself
    }
    const seen = new Set(readSeen());
    const fresh = fired.filter((reminder) => !seen.has(keyOf(reminder)));
    const open = new Set(fired.map(keyOf));
    setAlerts((shown) => {
      const kept = shown.filter((reminder) => open.has(keyOf(reminder))); // done / snoozed elsewhere: gone
      const keptKeys = new Set(kept.map(keyOf));
      return [...kept, ...fresh.filter((reminder) => !keptKeys.has(keyOf(reminder)))];
    });
    if (fresh.length) {
      fresh.forEach(notify);
      remember(fresh.map(keyOf));
    }
  }, []);
  useLive(["tasks"], load);

  async function act(reminder: FiredReminder, action: "done" | "snooze") {
    setBusy(`${action}:${reminder.id}`);
    setError(null);
    try {
      await (action === "done" ? api.markTaskDone(reminder.id) : api.snoozeTask(reminder.id, 10));
      setAlerts((shown) => shown.filter((item) => item.id !== reminder.id));
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusy(null);
    }
  }

  async function askPermission() {
    localStorage.setItem(ASKED_KEY, "1"); // asked once; the browser remembers the answer
    setAskable(false);
    try {
      await Notification.requestPermission();
    } catch {
      // older browsers: the toast keeps working
    }
  }

  if (!alerts.length) return null;
  return (
    <div aria-live="polite" className="fixed bottom-4 right-4 z-50 flex w-[min(24rem,calc(100vw-2rem))] flex-col gap-2 mobile:bottom-[calc(5.5rem+env(safe-area-inset-bottom))]">
      {alerts.map((reminder) => (
        <div key={keyOf(reminder)} role="alert" aria-label={`Reminder ${reminder.id}`} className="rounded-xl border border-lantern-400/50 bg-night-850 p-3 shadow-lg">
          <div className="flex items-start gap-2">
            <AlarmClock size={18} className="mt-0.5 shrink-0 text-lantern-300" aria-hidden="true" />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-mist-50">Reminder: {reminder.title}</p>
              {reminder.due_at && <p className="text-xs text-mist-400">Due {formatTime(reminder.due_at, timezone)}</p>}
            </div>
            <button
              type="button"
              aria-label="Hide this reminder"
              className="rounded p-1 text-mist-400 hover:bg-night-800 hover:text-mist-100"
              onClick={() => setAlerts((shown) => shown.filter((item) => keyOf(item) !== keyOf(reminder)))}
            >
              <X size={14} aria-hidden="true" />
            </button>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            <Button size="sm" busy={busy === `done:${reminder.id}`} disabled={busy !== null} onClick={() => void act(reminder, "done")}>
              Done
            </Button>
            <Button size="sm" variant="ghost" busy={busy === `snooze:${reminder.id}`} disabled={busy !== null} onClick={() => void act(reminder, "snooze")}>
              Snooze 10 min
            </Button>
            {askable && (
              <Button size="sm" variant="ghost" icon={<BellRing size={14} aria-hidden="true" />} onClick={() => void askPermission()}>
                Desktop alerts
              </Button>
            )}
          </div>
        </div>
      ))}
      {error && (
        <p role="status" className="rounded-lg border border-clay-500/40 bg-night-850 px-3 py-2 text-xs text-clay-300">
          {error}
        </p>
      )}
    </div>
  );
}
