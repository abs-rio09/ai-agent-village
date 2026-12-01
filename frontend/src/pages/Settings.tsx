import { Download, Eye, Lightbulb, LogOut, MonitorSmartphone, Sunrise } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { api, errorMessage, type DeviceSession } from "../api";
import AiBrain from "../components/AiBrain";
import { formatTime } from "../components/agents";
import { PageHeader, plural } from "../components/org";
import { Button, ErrorBanner } from "../components/ui";
import { publishPreferences, usePreferences } from "../prefs";

// Application Settings. "AI brain" (M7-A) and "Devices & sessions" (DEV-APP-01) exist so far;
// the other settings of this page arrive in M12 (v2 order) and are not faked here.

function DevicesAndSessions({ timezone }: { timezone?: string }) {
  const [sessions, setSessions] = useState<DeviceSession[] | null>(null);
  const [error, setError] = useState<string | null>(null); // loading the list
  const [actionError, setActionError] = useState<string | null>(null); // a revoke that failed
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState<number | "others" | null>(null);

  const reload = useCallback(async () => {
    try {
      setSessions(await api.sessions());
      setError(null);
    } catch (cause) {
      setError(errorMessage(cause, "Could not load the devices."));
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function run(target: number | "others", action: () => Promise<{ revoked: number }>, done: (count: number) => string) {
    setBusy(target);
    setActionError(null);
    setNotice(null);
    try {
      const result = await action();
      setNotice(done(result.revoked));
    } catch (cause) {
      setActionError(errorMessage(cause, "The device could not be logged out."));
    } finally {
      await reload(); // show what the server really has, also after a failure
      setBusy(null);
    }
  }

  const others = (sessions ?? []).filter((session) => !session.current);
  return (
    <section className="panel space-y-4 p-5" aria-label="Devices & sessions">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="flex items-center gap-2 text-lg font-semibold text-mist-50">
            <MonitorSmartphone size={18} aria-hidden="true" className="text-river-300" />
            Devices &amp; sessions
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-mist-400">
            Every browser or installed app that is logged in to the village right now. Revoke a device you no longer use
            or have lost: it is logged out at once.
          </p>
        </div>
        <Button
          variant="danger"
          size="sm"
          disabled={others.length === 0}
          busy={busy === "others"}
          icon={<LogOut size={14} aria-hidden="true" />}
          onClick={() =>
            void run(
              "others",
              () => api.revokeOtherSessions(),
              (count) => `Logged out ${plural(count, "other device")}.`,
            )
          }
        >
          Log out all other devices
        </Button>
      </div>

      {(actionError || error) && <ErrorBanner>{actionError ?? error}</ErrorBanner>}
      {notice && (
        <p role="status" className="text-sm text-paddy-300">
          {notice}
        </p>
      )}

      {sessions === null ? (
        !error && <p className="text-sm text-mist-400">Loading the devices…</p>
      ) : (
        <ul className="divide-y divide-night-700/70" aria-label="Logged-in devices">
          {sessions.map((session) => (
            <li key={session.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3" aria-label={session.device}>
              {/* basis: on a narrow screen the button or note wraps below instead of squeezing the name */}
              <div className="min-w-0 flex-1 basis-60">
                <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-mist-50">
                  {session.device}
                  {session.current && (
                    <span className="rounded-full border border-paddy-500/40 bg-paddy-500/10 px-2 py-0.5 font-mono text-[10px] uppercase tracking-[0.12em] text-paddy-300">
                      This device
                    </span>
                  )}
                </p>
                <p className="mt-0.5 font-mono text-[11px] text-mist-500">
                  logged in {formatTime(session.created_at, timezone)} · last seen {formatTime(session.last_seen_at, timezone)}
                </p>
              </div>
              {session.current ? (
                <p className="text-xs text-mist-400">Use “Log out” at the top to end this one.</p>
              ) : (
                <Button
                  variant="ghost"
                  size="sm"
                  busy={busy === session.id}
                  disabled={busy !== null}
                  aria-label={`Revoke ${session.device}`}
                  onClick={() =>
                    void run(
                      session.id,
                      () => api.revokeSession(session.id),
                      () => `Logged out ${session.device}.`,
                    )
                  }
                >
                  Revoke
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      <p className="text-xs text-mist-500">
        The device name comes from the browser at login (for example “Chrome on Android”). “Last seen” is updated about
        once a minute while a device is in use. A session ends by itself after 7 days.
      </p>
    </section>
  );
}

/** DEV-UX-02: one switch for pages and options that are not built yet. Off by default. */
function UpcomingFeatures() {
  const { show_upcoming: showUpcoming } = usePreferences();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function toggle(value: boolean) {
    setBusy(true);
    setError(null);
    try {
      publishPreferences(await api.setPreferences({ show_upcoming: value }));
    } catch (cause) {
      setError(errorMessage(cause, "The setting could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel space-y-3 p-5" aria-label="Interface">
      <h2 className="flex items-center gap-2 text-lg font-semibold text-mist-50">
        <Eye size={18} aria-hidden="true" className="text-river-300" />
        Interface
      </h2>
      <label className="flex items-start gap-3 text-sm text-mist-100">
        <input type="checkbox" className="mt-1" checked={showUpcoming} disabled={busy} onChange={(event) => void toggle(event.target.checked)} />
        <span>
          <span className="block font-medium">Show upcoming features</span>
          <span className="block text-xs text-mist-400">
            Also list the pages and options that are not built yet (they only say “Coming in M…”). Off keeps the menu to what
            really works.
          </span>
        </span>
      </label>
      {error && <ErrorBanner>{error}</ErrorBanner>}
    </section>
  );
}

/** DEV-M9-A: when the daily brief comes, or none at all. */
function DailyBrief({ timezone }: { timezone?: string }) {
  const prefs = usePreferences();
  const [time, setTime] = useState(prefs.brief_time);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => setTime(prefs.brief_time), [prefs.brief_time]);

  async function save(change: { brief_on?: boolean; brief_time?: string }) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await api.setPreferences(change);
      publishPreferences(saved);
      setNotice(saved.brief_on ? `Saved: the brief comes at ${saved.brief_time}.` : "Saved: no daily brief.");
    } catch (cause) {
      setError(errorMessage(cause, "The setting could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel space-y-3 p-5" aria-label="Daily brief">
      <h2 className="flex items-center gap-2 text-lg font-semibold text-mist-50">
        <Sunrise size={18} aria-hidden="true" className="text-river-300" />
        Daily brief
      </h2>
      <p className="max-w-2xl text-sm text-mist-400">
        Once a day, one card in the chat “Daily brief”: what is due today, what is overdue, how many tasks are open, what failed
        since yesterday and what waits for your approval — counted from the village database, no AI. Nothing to say, no card.
      </p>
      <label className="flex items-center gap-3 text-sm text-mist-100">
        <input type="checkbox" checked={prefs.brief_on} disabled={busy} onChange={(event) => void save({ brief_on: event.target.checked })} />
        Post the daily brief
      </label>
      <div className="flex flex-wrap items-end gap-2">
        <label className="text-sm text-mist-200" htmlFor="brief-time">
          Time ({timezone ?? "village time"})
          <input id="brief-time" type="time" className="input mt-1 block w-32" value={time} disabled={busy || !prefs.brief_on} onChange={(event) => setTime(event.target.value)} />
        </label>
        <Button size="sm" busy={busy} disabled={!prefs.brief_on || !/^\d{2}:\d{2}$/.test(time) || time === prefs.brief_time} onClick={() => void save({ brief_time: time })}>
          Save time
        </Button>
      </div>
      {notice && <p role="status" className="text-xs text-paddy-300">{notice}</p>}
      {error && <ErrorBanner>{error}</ErrorBanner>}
    </section>
  );
}

/** DEV-M9-C: the owner's feature ideas, and everything rated, as one Markdown file for Claude Code. */
function FeedbackExport() {
  const [idea, setIdea] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (idea.trim().length < 3) return setError("Write the idea in a few words.");
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await api.addIdea(idea.trim());
      setIdea("");
      setNotice(`Idea #${saved.id} saved.`);
    } catch (cause) {
      setError(errorMessage(cause, "The idea could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel space-y-3 p-5" aria-label="Feedback and ideas">
      <h2 className="flex items-center gap-2 text-lg font-semibold text-mist-50">
        <Lightbulb size={18} aria-hidden="true" className="text-river-300" />
        Feedback &amp; feature ideas
      </h2>
      <p className="max-w-2xl text-sm text-mist-400">
        Your 👍 / 👎 on answers and agent results, and your feature ideas (here, or “idea: …” in the chat), in one Markdown
        file — written so you can hand it to Claude Code.
      </p>
      <form onSubmit={(event) => void save(event)} className="flex flex-wrap items-end gap-2">
        <label className="min-w-0 flex-1 text-sm text-mist-200" htmlFor="idea-text">
          New feature idea
          <input id="idea-text" className="input mt-1 block w-full" maxLength={2000} value={idea} onChange={(event) => setIdea(event.target.value)} placeholder="for example: a weekly study summary" />
        </label>
        <Button size="sm" type="submit" busy={busy}>
          Save idea
        </Button>
      </form>
      <a href="/api/feedback/export.md" download className="inline-flex items-center gap-1.5 text-sm font-medium text-lantern-300 hover:underline">
        <Download size={14} aria-hidden="true" /> Export feedback + feature ideas (.md)
      </a>
      {notice && <p role="status" className="text-xs text-paddy-300">{notice}</p>}
      {error && <ErrorBanner>{error}</ErrorBanner>}
    </section>
  );
}

export default function SettingsPage({ timezone }: { timezone?: string }) {
  const { show_upcoming: showUpcoming } = usePreferences();
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="System"
        title="Application Settings"
        intro={
          showUpcoming
            ? "The chat's AI brain, the interface and which devices are logged in to your village. The other settings of this page — village name, timezone and password — are not built yet (coming in M12)."
            : "The chat's AI brain, the interface and which devices are logged in to your village."
        }
      />
      <AiBrain />
      <DailyBrief timezone={timezone} />
      <FeedbackExport />
      <UpcomingFeatures />
      <DevicesAndSessions timezone={timezone} />
    </div>
  );
}
