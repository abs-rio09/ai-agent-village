// Settings → AI brain (D-AI-01 revised): which brain answers open questions in chat. Demo is the
// default; Ollama (a small model on this PC, 127.0.0.1:11434) is opt-in. Claude API is listed as
// "later" and cannot be chosen. No key is needed, so nothing secret is shown or stored here.

import { BrainCircuit, CircleCheck, CircleX, PlugZap, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation } from "react-router";

import { api, errorMessage, type AiSettings, type AiTestResult, type BrainChoice, type OllamaModels } from "../api";
import { publishBrain } from "../brain";
import { usePreferences } from "../prefs";
import { BELOW_STICKY_HEADER, Button, ErrorBanner, cx } from "./ui";

export default function AiBrain() {
  const { show_upcoming: showUpcoming } = usePreferences();
  // The chat's brain chip links here (/settings#ai-brain): bring the section into view.
  const section = useRef<HTMLElement>(null);
  const { hash } = useLocation();
  useEffect(() => {
    if (hash === "#ai-brain") section.current?.scrollIntoView?.({ block: "start" });
  }, [hash]);
  const [settings, setSettings] = useState<AiSettings | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"brain" | "model" | "test" | null>(null);
  const [test, setTest] = useState<AiTestResult | null>(null);
  const [models, setModels] = useState<OllamaModels | null>(null);
  const [listing, setListing] = useState(false);

  const reload = useCallback(async () => {
    try {
      const loaded = await api.aiSettings();
      setSettings(loaded);
      publishBrain(loaded); // the header pill and the chat chip follow (DEV-UI-02)
      setLoadError(null);
    } catch (cause) {
      setLoadError(errorMessage(cause, "Could not load the AI brain settings."));
    }
  }, []);

  const listModels = useCallback(async () => {
    setListing(true);
    try {
      setModels(await api.ollamaModels());
    } catch (cause) {
      setModels({ models: [], error: errorMessage(cause, "Could not ask Ollama for its models.") });
    } finally {
      setListing(false);
    }
  }, []);

  useEffect(() => {
    void reload();
    void listModels();
  }, [reload, listModels]);

  async function run(what: NonNullable<typeof busy>, action: () => Promise<AiSettings>) {
    setBusy(what);
    setActionError(null);
    try {
      const changed = await action();
      setSettings(changed);
      publishBrain(changed);
    } catch (cause) {
      setActionError(errorMessage(cause));
    } finally {
      setBusy(null);
    }
  }

  async function runTest() {
    setBusy("test");
    setTest(null);
    try {
      setTest(await api.testAi());
    } catch (cause) {
      setTest({ ok: false, message: errorMessage(cause), kind: "refused", seconds: null });
    } finally {
      setBusy(null);
    }
  }

  const ollama = settings?.ollama;
  const choose = (brain: BrainChoice) => void run("brain", () => api.setBrain(brain));
  // The saved model stays in the list even when Ollama does not report it (not pulled, or not running).
  const options = ollama ? Array.from(new Set([ollama.model, ...(models?.models ?? [])])).sort() : [];
  const notPulled = ollama && models && !models.error && !models.models.includes(ollama.model);
  return (
    <section ref={section} id="ai-brain" className={cx("panel space-y-4 p-5", BELOW_STICKY_HEADER)} aria-label="AI brain">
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
      {settings === null || ollama === undefined ? (
        !loadError && <p className="text-sm text-mist-400">Loading…</p>
      ) : (
        <>
          <fieldset className="space-y-2" disabled={busy !== null}>
            <legend className="mb-1 text-sm font-medium text-mist-100">Chat brain</legend>
            {(
              [
                ["demo", "Demo", "Fixed rules, no AI model. Always works."],
                [
                  "ollama",
                  "Ollama (local)",
                  `A small AI model on this PC (${ollama.base_url}). Private, nothing leaves the PC; slow on this CPU and it can be wrong. When Ollama is off or does not answer, Demo answers instead.`,
                ],
              ] as const
            ).map(([id, label, note]) => (
              <label
                key={id}
                className={cx(
                  "flex cursor-pointer items-start gap-3 rounded-xl border px-3 py-2.5",
                  settings.brain === id ? "border-lantern-400/60 bg-lantern-400/5" : "border-night-700",
                )}
              >
                <input type="radio" name="brain" value={id} className="mt-1" checked={settings.brain === id} onChange={() => choose(id)} />
                <span>
                  <span className="block text-sm font-medium text-mist-50">{label}</span>
                  <span className="block text-xs text-mist-400">{note}</span>
                </span>
              </label>
            ))}
            {showUpcoming && (
              <label className="flex cursor-not-allowed items-start gap-3 rounded-xl border border-night-700 px-3 py-2.5 opacity-60">
                <input type="radio" name="brain" value="anthropic" className="mt-1" disabled checked={false} readOnly />
                <span>
                  <span className="block text-sm font-medium text-mist-50">Claude API — later</span>
                  <span className="block text-xs text-mist-400">Not built yet. It will come through the same interface.</span>
                </span>
              </label>
            )}
          </fieldset>

          <div className="space-y-3 rounded-xl border border-night-700 p-4">
            <h3 className="text-sm font-semibold text-mist-50">Ollama</h3>
            <div className="flex flex-wrap items-end gap-2">
              <label className="block text-sm text-mist-200" htmlFor="ollamaModel">
                Model
                <select
                  id="ollamaModel"
                  className="input mt-1 min-w-56 font-mono text-sm"
                  value={ollama.model}
                  disabled={busy !== null}
                  onChange={(event) => {
                    setTest(null);
                    void run("model", () => api.setOllamaModel(event.target.value));
                  }}
                >
                  {options.map((name) => (
                    <option key={name} value={name}>
                      {name}
                    </option>
                  ))}
                </select>
              </label>
              <Button
                variant="ghost"
                size="sm"
                icon={<RefreshCw size={14} aria-hidden="true" />}
                busy={listing}
                disabled={listing}
                onClick={() => void listModels()}
              >
                Refresh list
              </Button>
              <Button
                variant="ghost"
                size="sm"
                icon={<PlugZap size={14} aria-hidden="true" />}
                busy={busy === "test"}
                disabled={busy !== null}
                onClick={() => void runTest()}
              >
                Test connection
              </Button>
            </div>
            {models?.error && (
              <p data-testid="ollama-models-error" className="text-xs text-clay-300">
                {models.error}
              </p>
            )}
            {notPulled && (
              <p data-testid="ollama-model-missing" className="text-xs text-clay-300">
                {ollama.model} is not pulled yet: run <code className="font-mono">ollama pull {ollama.model}</code>.
              </p>
            )}
            <p className="text-xs text-mist-500">
              Kept light for 8 GB RAM: last {ollama.history_messages} messages as context, {ollama.num_ctx}-token context, at most ~
              {ollama.max_answer_tokens} answer tokens, the model unloads {ollama.keep_alive} after the last answer, {ollama.timeout_seconds} s
              timeout. Test connection makes one tiny real call.
            </p>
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
