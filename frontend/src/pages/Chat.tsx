// Chat home (M6 Chat, docs/ASSISTANT.md §3–4): conversation list on the left, the chat in the
// middle, a small status strip on top. Answers stream from POST …/messages (D-V2-02); the page
// itself stays live with useLive (D-UI-01), never with its own timer.

import { ArrowUp, BrainCircuit, ListChecks, MessageSquarePlus, PanelLeft, PanelLeftClose, Pencil, Search, ShieldCheck, Square, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Link, useSearchParams } from "react-router";

import { api, errorMessage, isConnectionError, onServerReached, type BrainChoice, type ChatMessage, type ChatSearchHit, type Conversation, type OverviewStats } from "../api";
import { Dialog } from "../components/Dialog";
import Markdown from "../components/Markdown";
import { Thumbs } from "../components/Thumbs";
import { ChatTaskCard } from "../components/ChatTaskCard";
import { Button, ErrorBanner, cx } from "../components/ui";
import { useIsMobile } from "../hooks";
import { LIVE_TEXT, useLive, useLiveStatus } from "../live";
import { useSession } from "../session";
import { useActiveBrain } from "../brain";

// ---------------------------------------------------------------- small pieces

// D-AI-01 (revised): every answer says who wrote it — "Demo" or "Ollama · <model> (local)".
// "rules": help, status or work → Task answered by fixed rules while an AI brain is on (DEV-UI-01).
export const PROVIDER_LABEL: Record<string, string> = {
  demo: "Demo",
  rules: "Rules",
  ollama: "Ollama (local)",
  anthropic: "Claude API",
};

export function providerLabel(provider: string, model?: string | null): string {
  if (provider === "ollama" && model) return `Ollama · ${model} (local)`;
  return PROVIDER_LABEL[provider] ?? provider;
}

export function ProviderBadge({ provider, model }: { provider: string | null; model?: string | null }) {
  if (!provider) return null;
  return (
    <span
      data-testid="provider-badge"
      title="Which AI brain answered"
      className="rounded border border-night-600 px-1.5 font-mono text-[10px] tracking-wide text-mist-400"
    >
      {providerLabel(provider, model)}
    </span>
  );
}

function StatusStrip() {
  const [stats, setStats] = useState<OverviewStats | null>(null);
  const [failed, setFailed] = useState(false);
  const live = useLiveStatus();
  useLive(["tasks", "approvals"], async () => {
    try {
      setStats(await api.statsOverview());
      setFailed(false);
    } catch {
      setFailed(true);
    }
  });
  const value = (n: number | undefined) => (stats && !failed ? String(n) : "—");
  return (
    <div data-testid="status-strip" className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-night-700 px-4 py-2 text-xs text-mist-300">
      <Link to="/tasks" className="inline-flex items-center gap-1.5 hover:text-mist-50">
        <ListChecks size={13} aria-hidden="true" />
        Running tasks <span data-testid="strip-running" className="font-mono font-semibold text-mist-50">{value(stats?.running_tasks)}</span>
      </Link>
      <Link to="/approvals" className="inline-flex items-center gap-1.5 hover:text-mist-50">
        <ShieldCheck size={13} aria-hidden="true" />
        Pending approvals{" "}
        <span data-testid="strip-approvals" className={cx("font-mono font-semibold", stats && stats.pending_approvals > 0 ? "text-lantern-300" : "text-mist-50")}>
          {value(stats?.pending_approvals)}
        </span>
      </Link>
      <span className="ml-auto font-mono text-[10px] text-mist-500">{LIVE_TEXT[live]}</span>
    </div>
  );
}

// ---------------------------------------------------------------- the conversation list

function ConversationList({
  conversations,
  activeId,
  onOpen,
  onNew,
  onRename,
  onDelete,
}: {
  conversations: Conversation[] | null;
  activeId: number | null;
  onOpen: (id: number) => void;
  onNew: () => void;
  onRename: (conversation: Conversation, title: string) => Promise<void>;
  onDelete: (conversation: Conversation) => void;
}) {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<ChatSearchHit[] | null>(null);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [draft, setDraft] = useState("");

  useEffect(() => {
    const q = query.trim();
    if (!q) {
      setHits(null);
      setSearchError(null);
      return;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      api
        .searchChats(q)
        .then((found) => !cancelled && (setHits(found), setSearchError(null)))
        .catch((cause: unknown) => !cancelled && setSearchError(errorMessage(cause)));
    }, 250);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query]);

  async function saveRename(conversation: Conversation) {
    const title = draft.trim();
    if (title && title !== conversation.title) await onRename(conversation, title);
    setEditing(null);
  }

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="space-y-2 p-3">
        <Button className="w-full" icon={<MessageSquarePlus size={16} aria-hidden="true" />} onClick={onNew}>
          New chat
        </Button>
        <label className="relative block">
          <span className="sr-only">Search chats</span>
          <Search size={14} aria-hidden="true" className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-mist-500" />
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search chats"
            className="w-full rounded-lg border border-night-600 bg-night-900 py-2 pl-8 pr-2 text-sm text-mist-100 placeholder:text-mist-500 focus:border-lantern-400 focus:outline-none"
          />
        </label>
      </div>
      <div className="thin-scroll min-h-0 flex-1 overflow-y-auto px-2 pb-3">
        {searchError && <p role="alert" className="px-2 text-xs text-clay-300">{searchError}</p>}
        {hits !== null ? (
          <ul aria-label="Search results" className="space-y-0.5">
            {hits.length === 0 && <li className="px-2 py-1 text-xs text-mist-500">No chat contains “{query.trim()}”.</li>}
            {hits.map((hit) => (
              <li key={`${hit.conversation_id}-${hit.message_id ?? "t"}`}>
                <button
                  type="button"
                  onClick={() => onOpen(hit.conversation_id)}
                  className="w-full rounded-lg px-2 py-1.5 text-left hover:bg-night-800"
                >
                  <span className="block truncate text-[13px] text-mist-100">{hit.title}</span>
                  <span className="block truncate text-[11px] text-mist-500">{hit.snippet}</span>
                </button>
              </li>
            ))}
          </ul>
        ) : conversations === null ? (
          <p className="px-2 text-xs text-mist-500">Loading chats…</p>
        ) : conversations.length === 0 ? (
          <p className="px-2 text-xs text-mist-500">No chats yet.</p>
        ) : (
          <ul aria-label="Chats" className="space-y-0.5">
            {conversations.map((conversation) => (
              <li key={conversation.id} className="group relative">
                {editing === conversation.id ? (
                  <input
                    autoFocus
                    aria-label="New name"
                    value={draft}
                    maxLength={120}
                    onChange={(event) => setDraft(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter") void saveRename(conversation);
                      if (event.key === "Escape") setEditing(null);
                    }}
                    onBlur={() => void saveRename(conversation)}
                    className="w-full rounded-lg border border-lantern-400 bg-night-900 px-2 py-1.5 text-[13px] text-mist-50 focus:outline-none"
                  />
                ) : (
                  <>
                    <button
                      type="button"
                      aria-current={conversation.id === activeId ? "true" : undefined}
                      onClick={() => onOpen(conversation.id)}
                      className={cx(
                        "w-full truncate rounded-lg py-1.5 pl-2 pr-16 text-left text-[13px] transition mobile:min-h-11",
                        conversation.id === activeId ? "bg-night-700/80 text-mist-50" : "text-mist-300 hover:bg-night-800 hover:text-mist-50",
                      )}
                    >
                      {conversation.title}
                    </button>
                    <span className="absolute right-1 top-1/2 flex -translate-y-1/2 gap-0.5 opacity-100 sm:opacity-0 sm:group-focus-within:opacity-100 sm:group-hover:opacity-100">
                      <button
                        type="button"
                        aria-label={`Rename ${conversation.title}`}
                        onClick={() => {
                          setDraft(conversation.title);
                          setEditing(conversation.id);
                        }}
                        className="grid size-7 place-items-center rounded text-mist-400 hover:bg-night-700 hover:text-mist-50"
                      >
                        <Pencil size={12} aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete ${conversation.title}`}
                        onClick={() => onDelete(conversation)}
                        className="grid size-7 place-items-center rounded text-mist-400 hover:bg-night-700 hover:text-clay-300"
                      >
                        <Trash2 size={12} aria-hidden="true" />
                      </button>
                    </span>
                  </>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- messages

function MessageView({
  message,
}: {
  message: Pick<ChatMessage, "role" | "content" | "provider" | "model" | "task_id"> & { streaming?: boolean; id?: number; rating?: number | null };
}) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div data-testid="user-message" className="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl rounded-br-sm bg-night-700 px-3.5 py-2 text-[15px] text-mist-50">
          {message.content}
        </div>
      </div>
    );
  }
  return (
    <div data-testid="assistant-message" className="max-w-[92%] text-[15px] text-mist-100">
      <div className="mb-1 flex items-center gap-2">
        <span className="text-xs font-semibold text-lantern-300">Village Assistant</span>
        <ProviderBadge provider={message.provider} model={message.model} />
        {message.streaming && <span className="text-[11px] text-mist-500">writing…</span>}
      </div>
      {message.streaming && !message.content ? (
        <p data-testid="thinking" role="status" className="flex items-center gap-2 text-sm text-mist-400">
          <span className="flex gap-1" aria-hidden="true">
            <span className="size-1.5 animate-bounce rounded-full bg-lantern-300 [animation-delay:-0.3s]" />
            <span className="size-1.5 animate-bounce rounded-full bg-lantern-300 [animation-delay:-0.15s]" />
            <span className="size-1.5 animate-bounce rounded-full bg-lantern-300" />
          </span>
          thinking…
        </p>
      ) : (
        <Markdown text={message.content} />
      )}
      {message.task_id !== null && <ChatTaskCard taskId={message.task_id} />}
      {message.id !== undefined && !message.streaming && (
        <div className="mt-1">
          <Thumbs target="chat_message" targetId={message.id} initial={message.rating} />
        </div>
      )}
    </div>
  );
}

interface Pending {
  user: string;
  answer: string;
  provider: string | null;
  model: string | null;
}

// ---------------------------------------------------------------- layout helpers (DEV-UI-01)

/** "Good morning / afternoon / evening" by the hour of this PC's clock. */
export function greeting(hour: number, name?: string | null): string {
  const part = hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening";
  const who = name?.trim();
  return who ? `Good ${part}, ${who}` : `Good ${part}`;
}

/** The chip under the input: "Demo" or "Ollama · <model>". */
export function brainChipText(brain: BrainChoice, model: string | null): string {
  return brain === "ollama" && model ? `Ollama · ${model}` : brain === "ollama" ? "Ollama" : "Demo";
}

// The conversation list can be folded away (desktop). Remembered per browser; storage may be
// blocked (private mode, quota), so every access is wrapped.
export const SIDEBAR_KEY = "village.chat.sidebar";

function readSidebarOpen(): boolean {
  try {
    return window.localStorage.getItem(SIDEBAR_KEY) !== "closed";
  } catch {
    return true;
  }
}

function writeSidebarOpen(open: boolean): void {
  try {
    window.localStorage.setItem(SIDEBAR_KEY, open ? "open" : "closed");
  } catch {
    // not remembered; the toggle still works for this visit
  }
}

const COMPOSER_MAX_PX = 208; // about 8 lines of 15 px text plus padding

// DEV-UX-01: suggestions on the empty chat. `send` chips ask at once; a `fill` chip puts a
// template in the input with the cursor at `cursor`, for the owner to finish.
export const SUGGESTIONS: readonly { label: string; text: string; cursor?: number }[] = [
  { label: "What tasks are open?", text: "What tasks are open?" },
  { label: "remind me to … tomorrow at 9am", text: "remind me to  tomorrow at 9am", cursor: "remind me to ".length },
  { label: "status", text: "status" },
  { label: "help", text: "help" },
];

// ---------------------------------------------------------------- the page

export default function ChatPage() {
  const [params, setParams] = useSearchParams();
  const activeId = Number(params.get("c")) || null;
  const isMobile = useIsMobile();
  const [listOpen, setListOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(readSidebarOpen);
  const { state: session } = useSession();
  const ownerName = session.phase === "authed" ? session.village.chairman_name : null;
  const box = useRef<HTMLTextAreaElement>(null);
  const [conversations, setConversations] = useState<Conversation[] | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  // A load/send error. `offline`: the server could not be reached — cleared by itself as soon as
  // the server answers again or the live stream reconnects (DEV-UI-02).
  const [loadFailure, setLoadFailure] = useState<{ message: string; offline: boolean } | null>(null);
  const loadError = loadFailure?.message ?? null;
  const setLoadError = useCallback((cause: unknown) => {
    setLoadFailure(cause === null ? null : { message: errorMessage(cause), offline: isConnectionError(cause) });
  }, []);
  const clearOffline = useCallback(() => setLoadFailure((now) => (now?.offline ? null : now)), []);
  const live = useLiveStatus();
  const [pending, setPending] = useState<Pending | null>(null);
  const [busy, setBusy] = useState(false);
  // What the last answer ended with, if not a normal "done": an error, or a Stop.
  const [notice, setNotice] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [deleting, setDeleting] = useState<Conversation | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const streaming = useRef<AbortController | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  // Which brain answers open questions: the same store as the header pill (src/brain.ts).
  // Demo until the server says otherwise.
  const activeBrain = useActiveBrain();
  const brain: BrainChoice = activeBrain?.brain ?? "demo";
  const brainModel = activeBrain?.model ?? null;

  useEffect(() => onServerReached(clearOffline), [clearOffline]);
  useEffect(() => {
    if (live === "live") clearOffline();
  }, [live, clearOffline]);

  const open = useCallback(
    (id: number | null) => {
      setParams(id === null ? {} : { c: String(id) });
      setListOpen(false);
    },
    [setParams],
  );

  const loadConversations = useCallback(async () => {
    try {
      setConversations(await api.conversations());
      clearOffline();
    } catch (cause) {
      setLoadError(cause);
    }
  }, [setLoadError, clearOffline]);

  const loadMessages = useCallback(async () => {
    if (activeId === null) {
      setMessages([]);
      return;
    }
    if (streaming.current) return; // the stream shows it; asked again when it ends
    try {
      setMessages(await api.chatMessages(activeId));
      setLoadError(null);
    } catch (cause) {
      setLoadError(cause);
    }
  }, [activeId, setLoadError]);

  useEffect(() => setNotice(null), [activeId]);
  useLive(["chat"], loadConversations);
  useLive(["chat"], loadMessages, activeId ?? 0);

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [messages, pending?.answer]);

  // The input grows with its text up to ~8 lines, then scrolls.
  useLayoutEffect(() => {
    const element = box.current;
    if (!element) return;
    element.style.height = "auto";
    element.style.height = `${Math.min(element.scrollHeight, COMPOSER_MAX_PX)}px`;
  }, [text]);

  function toggleSidebar() {
    setSidebarOpen((now) => {
      writeSidebarOpen(!now);
      return !now;
    });
  }

  function suggest(chip: (typeof SUGGESTIONS)[number]) {
    if (chip.cursor === undefined) {
      void send(undefined, chip.text);
      return;
    }
    setText(chip.text);
    requestAnimationFrame(() => {
      box.current?.focus();
      box.current?.setSelectionRange(chip.cursor!, chip.cursor!);
    });
  }

  async function send(event?: FormEvent, chosen?: string) {
    event?.preventDefault();
    const content = (chosen ?? text).trim();
    if (!content || busy) return;
    let id = activeId;
    try {
      if (id === null) {
        const created = await api.createConversation();
        id = created.id;
        open(id);
      }
    } catch (cause) {
      setLoadError(cause);
      return;
    }
    const controller = new AbortController();
    streaming.current = controller;
    setBusy(true);
    setNotice(null);
    if (chosen === undefined) setText("");
    setPending({ user: content, answer: "", provider: null, model: null });
    let failure: string | null = null;
    try {
      await api.streamChat(
        id,
        content,
        {
          onToken: (piece) => setPending((now) => (now ? { ...now, answer: now.answer + piece } : now)),
          onDone: (done) => {
            setPending((now) => (now ? { ...now, provider: done.provider, model: done.model ?? null } : now));
            if (done.notice) failure = `Ollama could not answer, so Demo replied: ${done.notice}`;
          },
          onError: (detail) => {
            failure = detail;
          },
        },
        controller.signal,
      );
    } catch (cause) {
      failure = errorMessage(cause);
    }
    streaming.current = null;
    if (controller.signal.aborted) setNotice("Stopped. The part shown so far is kept in this chat.");
    else if (failure) setNotice(failure);
    try {
      setMessages(await api.chatMessages(id));
    } catch (cause) {
      setLoadError(cause);
    }
    setPending(null);
    setBusy(false);
    void loadConversations();
  }

  function stop() {
    streaming.current?.abort();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void send();
    }
  }

  async function rename(conversation: Conversation, title: string) {
    try {
      await api.renameConversation(conversation.id, title);
      await loadConversations();
    } catch (cause) {
      setLoadError(cause);
    }
  }

  async function confirmDelete() {
    if (!deleting) return;
    try {
      await api.deleteConversation(deleting.id);
      if (deleting.id === activeId) open(null);
      setDeleting(null);
      setDeleteError(null);
      await loadConversations();
    } catch (cause) {
      setDeleteError(errorMessage(cause));
    }
  }

  const active = conversations?.find((conversation) => conversation.id === activeId) ?? null;
  const list = (
    <ConversationList
      conversations={conversations}
      activeId={activeId}
      onOpen={open}
      onNew={() => open(null)}
      onRename={rename}
      onDelete={(conversation) => {
        setDeleteError(null);
        setDeleting(conversation);
      }}
    />
  );

  // Empty chat (Claude-style home): greeting and input in the middle. Once there is anything to
  // show, the messages fill the page and the input sits at the bottom. The <form> keeps its place
  // in the tree either way, so the textarea is not re-created (focus and text survive).
  const empty = messages.length === 0 && !pending;

  return (
    <div className="panel flex h-[calc(100dvh-8rem)] min-h-[24rem] overflow-hidden !p-0 mobile:h-[calc(100dvh-11rem-env(safe-area-inset-bottom))]">
      {!isMobile && sidebarOpen && <aside aria-label="Conversations" className="w-64 shrink-0 border-r border-night-700">{list}</aside>}
      {isMobile && listOpen && (
        <div className="fixed inset-0 z-40">
          <button type="button" aria-label="Close chats" tabIndex={-1} className="absolute inset-0 bg-black/60" onClick={() => setListOpen(false)} />
          <aside aria-label="Conversations" className="relative flex h-full w-[85%] max-w-xs flex-col border-r border-night-700 bg-night-900">
            <div className="flex justify-end p-1">
              <button type="button" aria-label="Close chats" onClick={() => setListOpen(false)} className="grid size-11 place-items-center rounded-lg text-mist-300">
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <div className="min-h-0 flex-1">{list}</div>
          </aside>
        </div>
      )}

      <section aria-label="Chat" className="flex min-w-0 flex-1 flex-col">
        <StatusStrip />
        <div className="flex items-center gap-2 border-b border-night-700 px-4 py-2">
          {isMobile ? (
            <button type="button" aria-label="Show chats" onClick={() => setListOpen(true)} className="grid size-11 place-items-center rounded-lg text-mist-300 hover:bg-night-800">
              <PanelLeft size={18} aria-hidden="true" />
            </button>
          ) : (
            <button
              type="button"
              aria-label={sidebarOpen ? "Hide chat list" : "Show chat list"}
              aria-expanded={sidebarOpen}
              title={sidebarOpen ? "Hide chat list" : "Show chat list"}
              onClick={toggleSidebar}
              className="grid size-9 place-items-center rounded-lg text-mist-300 hover:bg-night-800 hover:text-mist-50"
            >
              {sidebarOpen ? <PanelLeftClose size={18} aria-hidden="true" /> : <PanelLeft size={18} aria-hidden="true" />}
            </button>
          )}
          <h1 className="min-w-0 flex-1 truncate text-sm font-semibold text-mist-50">{active?.title ?? "New chat"}</h1>
        </div>

        <div
          className={cx("thin-scroll space-y-4 overflow-y-auto px-4", empty ? "shrink-0 pt-4" : "min-h-0 flex-1 py-4")}
          aria-live="polite"
        >
          {loadError && <ErrorBanner>{loadError}</ErrorBanner>}
          {messages.map((message) => (
            <MessageView key={message.id} message={message} />
          ))}
          {pending && (
            <>
              <MessageView message={{ role: "user", content: pending.user, provider: null, model: null, task_id: null }} />
              <MessageView message={{ role: "assistant", content: pending.answer, provider: pending.provider, model: pending.model, task_id: null, streaming: busy }} />
            </>
          )}
          {notice && !pending && <p role="status" data-testid="chat-notice" className="text-sm text-clay-300">{notice}</p>}
          <div ref={bottom} />
        </div>

        <div
          data-testid="composer"
          data-layout={empty ? "center" : "bottom"}
          className={cx("px-3 sm:px-4", empty ? "flex flex-1 flex-col justify-center pb-[12vh]" : "pb-3 pt-2")}
        >
          {empty && (
            <div data-testid="chat-empty" className="mx-auto mb-6 w-full max-w-2xl text-center">
              <h2 className="text-2xl font-semibold text-mist-50 sm:text-3xl">{greeting(new Date().getHours(), ownerName)}</h2>
              <p className="mt-2 text-sm text-mist-400">Ask the Village Assistant, or start with one of these.</p>
            </div>
          )}
          <form onSubmit={(event) => void send(event)} className="mx-auto w-full max-w-3xl">
            <div className="relative rounded-2xl border border-night-600 bg-night-900 shadow-lg shadow-black/20 focus-within:border-lantern-400">
              <label>
                <span className="sr-only">Message</span>
                <textarea
                  ref={box}
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                  onKeyDown={onKeyDown}
                  rows={1}
                  maxLength={8000}
                  placeholder="Message the Village Assistant…"
                  title="Enter sends, Shift+Enter starts a new line"
                  style={{ maxHeight: COMPOSER_MAX_PX }}
                  className="thin-scroll block min-h-14 w-full resize-none overflow-y-auto rounded-2xl bg-transparent py-4 pl-4 pr-14 text-[15px] leading-6 text-mist-50 placeholder:text-mist-500 focus:outline-none"
                />
              </label>
              <div className="absolute bottom-2.5 right-2.5">
                {busy ? (
                  <button
                    type="button"
                    aria-label="Stop"
                    title="Stop"
                    onClick={stop}
                    className="grid size-9 place-items-center rounded-xl border border-night-600 bg-night-800 text-mist-100 hover:bg-night-700"
                  >
                    <Square size={14} aria-hidden="true" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    aria-label="Send"
                    title="Send (Enter)"
                    disabled={!text.trim()}
                    className="grid size-9 place-items-center rounded-xl bg-lantern-400 text-night-950 hover:bg-lantern-300 disabled:cursor-not-allowed disabled:bg-night-700 disabled:text-mist-500"
                  >
                    <ArrowUp size={18} aria-hidden="true" />
                  </button>
                )}
              </div>
            </div>
          </form>
          {empty && (
            <div data-testid="suggestions" className="mx-auto mt-3 flex w-full max-w-3xl flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((chip) => (
                <button
                  key={chip.label}
                  type="button"
                  disabled={busy}
                  onClick={() => suggest(chip)}
                  className="min-h-9 rounded-full border border-night-600 bg-night-900 px-3 py-1 text-sm text-mist-200 hover:border-lantern-400 hover:text-mist-50 disabled:opacity-50"
                >
                  {chip.label}
                </button>
              ))}
            </div>
          )}
          <div className="mx-auto mt-2 flex w-full max-w-3xl justify-center">
            <Link
              to="/settings#ai-brain"
              data-testid="brain-chip"
              title="Which brain answers open questions — change it in Settings → AI brain"
              className="inline-flex items-center gap-1.5 rounded-full border border-night-600 px-2.5 py-0.5 font-mono text-[11px] text-mist-400 hover:border-night-500 hover:text-mist-100"
            >
              <BrainCircuit size={12} aria-hidden="true" />
              {brainChipText(brain, brainModel)}
            </Link>
          </div>
        </div>
      </section>

      {deleting && (
        <Dialog title="Delete this chat?" onClose={() => setDeleting(null)}>
          <p className="text-sm text-mist-300">
            “{deleting.title}” and its messages will be removed. Tasks it created stay in the Task Center.
          </p>
          {deleteError && <p role="alert" className="mt-2 text-sm text-clay-300">{deleteError}</p>}
          <div className="mt-5 flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setDeleting(null)}>Cancel</Button>
            <Button variant="danger" onClick={() => void confirmDelete()}>Delete</Button>
          </div>
        </Dialog>
      )}
    </div>
  );
}
