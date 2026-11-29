// Settings → AI brain (M7-A, D-AI-01): which brain answers open questions in chat. Demo is the
// default; Gemini (free tier) is opt-in and needs a key. The key is write-only: the server only
// says whether it is set and shows its last 4 characters.

import { BrainCircuit, CircleCheck, CircleX, KeyRound, PlugZap, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { api, errorMessage, type AiSettings, type AiTestResult, type BrainChoice } from "../api";
import { Button, ErrorBanner, Field, cx } from "./ui";

export default function AiBrain() {
  const [settings, setSettings] = useState<AiSettings | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState<"key" | "remove" | "brain" | "test" | null>(null);
  const [test, setTest] = useState<AiTestResult | null>(null);

  const reload = useCallback(async () => {
    try {
      setSettings(await api.aiSettings());
      setLoadError(null);
    } catch (cause) {
      setLoadError(errorMessage(cause, "Could not load the AI brain settings."));
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function run(what: NonNullable<typeof busy>, action: () => Promise<AiSettings>) {
    setBusy(what);
    setActionError(null);
    try {
      setSettings(await action());
      return true;
    } catch (cause) {
      setActionError(errorMessage(cause));
      return false;
    } finally {
      setBusy(null);
    }
  }

  async function saveKey(event: FormEvent) {
    event.preventDefault();
    if (!key.trim()) return;
    setTest(null);
    if (await run("key", () => api.saveGeminiKey(key.trim()))) setKey("");
  }

  async function runTest() {
    setBusy("test");
    setTest(null);
    try {
      setTest(await api.testAi());
    } catch (cause) {
      setTest({ ok: false, message: errorMessage(cause), kind: "refused" });
    } finally {
      setBusy(null);
    }
  }

  const gemini = settings?.gemini;
  const choose = (brain: BrainChoice) => void run("brain", () => api.setBrain(brain));
  return (
    <section className="panel space-y-4 p-5" aria-label="AI brain">
      <div>
        <h2 className="flex items-center gap-2 text-lg font-semibold text-mist-50">
          <BrainCircuit size={18} aria-hidden="true" className="text-river-300" />
          AI brain
        </h2>
        <p className="mt-1 max-w-2xl text-sm text-mist-400">
          Who answers open questions in chat. Work (“remind me…”, “@Agent …”) always becomes a Task, and <code>status</code>{" "}
          is always counted from the village database — whatever you choose here.
        </p>
      </div>

      {(loadError || actionError) && <ErrorBanner>{actionError ?? loadError}</ErrorBanner>}
      {settings === null || gemini === undefined ? (
        !loadError && <p className="text-sm text-mist-400">Loading…</p>
      ) : (
        <>
          <fieldset className="space-y-2" disabled={busy !== null}>
            <legend className="mb-1 text-sm font-medium text-mist-100">Chat brain</legend>
            {(
              [
                ["demo", "Demo", "Fixed rules, no AI model, no internet. Works without any key."],
                ["gemini", gemini.badge, `Google's Gemini API, model ${gemini.model}. Needs a key. NOT tested by the owner yet.`],
              ] as const
            ).map(([id, label, note]) => {
              const blocked = id === "gemini" && !gemini.key_set;
              return (
                <label
                  key={id}
                  className={cx(
                    "flex cursor-pointer items-start gap-3 rounded-xl border px-3 py-2.5",
                    settings.brain === id ? "border-lantern-400/60 bg-lantern-400/5" : "border-night-700",
                    blocked && "cursor-not-allowed opacity-60",
                  )}
                >
                  <input
                    type="radio"
                    name="brain"
                    value={id}
                    className="mt-1"
                    checked={settings.brain === id}
                    disabled={blocked}
                    onChange={() => choose(id)}
                  />
                  <span>
                    <span className="block text-sm font-medium text-mist-50">{label}</span>
                    <span className="block text-xs text-mist-400">
                      {note}
                      {blocked && " Save a key below first."}
                    </span>
                  </span>
                </label>
              );
            })}
            <p className="text-xs text-mist-500">Claude API and a local model (Ollama) come later; they are not built yet.</p>
          </fieldset>

          <div className="space-y-3 rounded-xl border border-night-700 p-4">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-mist-50">
              <KeyRound size={15} aria-hidden="true" /> Gemini API key
            </h3>
            <p data-testid="key-status" className="text-sm text-mist-200">
              {gemini.key_set ? (
                <>
                  Key set ✓ <span className="font-mono text-mist-400">····{gemini.key_last4 ?? ""}</span>
                </>
              ) : (
                "No key set."
              )}
            </p>
            <p className="text-xs text-mist-400">
              Free tier: Google may use what you send to improve its products. Do not send private or customer data while
              Gemini is on. Get a key at Google AI Studio (aistudio.google.com → Get API key).
            </p>
            <form onSubmit={(event) => void saveKey(event)} className="space-y-2">
              <Field id="geminiKey" label={gemini.key_set ? "Replace the key" : "Paste the key"} hint="Stored only in data/.env on this PC — never in the database, never shown again.">
                <input
                  id="geminiKey"
                  type="password"
                  className="input font-mono text-sm"
                  autoComplete="off"
                  spellCheck={false}
                  value={key}
                  aria-describedby="geminiKey-note"
                  onChange={(event) => setKey(event.target.value)}
                />
              </Field>
              <div className="flex flex-wrap gap-2">
                <Button type="submit" size="sm" busy={busy === "key"} disabled={!key.trim() || busy !== null}>
                  Save key
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  icon={<PlugZap size={14} aria-hidden="true" />}
                  busy={busy === "test"}
                  disabled={!gemini.key_set || busy !== null}
                  onClick={() => void runTest()}
                >
                  Test connection
                </Button>
                {gemini.key_set && (
                  <Button
                    variant="danger"
                    size="sm"
                    icon={<Trash2 size={14} aria-hidden="true" />}
                    busy={busy === "remove"}
                    disabled={busy !== null}
                    onClick={() => {
                      setTest(null);
                      void run("remove", () => api.removeGeminiKey());
                    }}
                  >
                    Remove key
                  </Button>
                )}
              </div>
            </form>
            {test && (
              <p
                role="status"
                data-testid="ai-test-result"
                className={cx("flex items-start gap-2 text-sm", test.ok ? "text-paddy-300" : "text-clay-300")}
              >
                {test.ok ? <CircleCheck size={16} aria-hidden="true" /> : <CircleX size={16} aria-hidden="true" />}
                <span>
                  {test.ok ? "OK — " : "Failed — "}
                  {test.message}
                </span>
              </p>
            )}
          </div>
        </>
      )}
    </section>
  );
}
