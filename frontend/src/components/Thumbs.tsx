// 👍/👎 on an assistant answer or an agent result (DEV-M9-C). One rating per item; clicking the
// chosen one again removes it. Stored on the server (PUT /api/feedback); nothing else changes.

import { ThumbsDown, ThumbsUp } from "lucide-react";
import { useEffect, useState } from "react";

import { api, errorMessage } from "../api";
import { cx } from "./ui";

export function Thumbs({ target, targetId, initial, load = false }: { target: "chat_message" | "task"; targetId: number; initial?: number | null; load?: boolean }) {
  const [rating, setRating] = useState<number | null>(initial ?? null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => setRating(initial ?? null), [initial]);
  useEffect(() => {
    if (!load || target !== "task") return;
    let live = true;
    api
      .taskRating(targetId)
      .then((found) => live && setRating(found.rating))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [load, target, targetId]);

  async function rate(value: 1 | -1) {
    const next = rating === value ? 0 : value;
    setBusy(true);
    setError(null);
    try {
      const saved = await api.rate(target, targetId, next);
      setRating(saved.rating);
    } catch (cause) {
      setError(errorMessage(cause, "Not saved."));
    } finally {
      setBusy(false);
    }
  }

  const button = (value: 1 | -1, label: string, Icon: typeof ThumbsUp) => (
    <button
      type="button"
      aria-label={label}
      aria-pressed={rating === value}
      disabled={busy}
      onClick={() => void rate(value)}
      className={cx(
        "rounded p-1 transition hover:bg-night-700 disabled:opacity-50",
        rating === value ? (value === 1 ? "text-paddy-300" : "text-clay-300") : "text-mist-500 hover:text-mist-200",
      )}
    >
      <Icon size={13} aria-hidden="true" />
    </button>
  );

  return (
    <span className="inline-flex items-center gap-0.5" data-testid={`thumbs-${target}-${targetId}`}>
      {button(1, "Good answer", ThumbsUp)}
      {button(-1, "Bad answer", ThumbsDown)}
      {error && (
        <span role="alert" className="ml-1 text-[11px] text-clay-300">
          {error}
        </span>
      )}
    </span>
  );
}
