// Small typed API client. Every request sends the session cookie; a 401 from any
// protected endpoint notifies the session layer, which sends the user to /login.

export type AiMode = "demo" | "ollama" | "anthropic";
export type DefaultStructure = "empty" | "standard";

export interface Health {
  status: "ok" | "degraded";
  version: string;
  db_ok: boolean;
  journal_mode: string | null;
  demo_mode: boolean;
  setup_completed: boolean;
  /** The in-process scheduler: "running" or "stopped". */
  scheduler?: string;
  scheduler_jobs?: number;
}

export interface SetupStatus {
  setup_completed: boolean;
}

export interface User {
  username: string;
  last_login_at: string | null;
}

export interface Village {
  id: number;
  name: string;
  chairman_name: string;
  timezone: string;
  ai_mode: AiMode;
  ollama_url: string | null;
  default_structure: DefaultStructure;
  created_at: string;
  anthropic_key_configured: boolean;
}

export interface SetupPayload {
  village_name: string;
  chairman_name: string;
  username: string;
  password: string;
  timezone: string;
  ai_mode: AiMode;
  ollama_url: string | null;
  anthropic_api_key: string | null;
  default_structure: DefaultStructure;
}

export interface SetupResult {
  setup_completed: boolean;
  username: string;
  village: Village;
  anthropic_api_key: "saved, not tested" | "not provided";
}

// ---- organization (M2) ----

export interface Office {
  id: number;
  kind: "ward" | "central";
  ward_id: number | null;
  name: string;
  description: string;
}

export interface UpazilaCounts {
  unions: number;
  wards: number;
  /** Ward offices only — the Central Administration office is listed separately. */
  offices: number;
}

export interface UnionCounts {
  wards: number;
  offices: number;
}

export interface TreeWard {
  id: number;
  number: number;
  name: string;
  responsibility: string;
  office: Office | null;
}

export interface TreeUnion {
  id: number;
  name: string;
  description: string;
  counts: UnionCounts;
  wards: TreeWard[];
}

export interface TreeUpazila {
  id: number;
  name: string;
  description: string;
  icon: string;
  template_key: string | null;
  counts: UpazilaCounts;
  unions: TreeUnion[];
}

export interface OrgTree {
  village: { id: number; name: string };
  central_office: Office | null;
  counts: UpazilaCounts;
  upazila_count: number;
  /** The most Wards one Union may hold (backend MAX_WARDS_PER_UNION). */
  max_wards_per_union: number;
  upazilas: TreeUpazila[];
}

export interface UnionTemplate {
  id: number;
  name: string;
  sort_order: number;
}

export interface WardTemplate {
  id: number;
  number: number;
  name: string;
  responsibility: string;
}

export interface Template {
  key: string;
  name: string;
  description: string;
  icon: string;
  sort_order: number;
  unions: UnionTemplate[];
  wards: WardTemplate[];
  /** The most ward names a template may hold (backend MAX_WARDS_PER_UNION). */
  max_wards: number;
}

export interface GenerateResult {
  unions_created: number;
  wards_created: number;
  offices_created: number;
  /** Template Unions that already exist in the Upazila and are left untouched. */
  skipped: number;
}

export interface StandardUpazilasResult {
  created: Array<{ id: number; name: string }>;
  skipped: string[];
}

export interface OverviewStats {
  upazilas: number;
  unions: number;
  wards: number;
  /** Every office, including Central Administration. */
  offices: number;
  ward_offices: number;
  /** Every agent, the Central Manager included. */
  agents: number;
  active_agents: number;
  /** Tasks by status, without the scheduler's health checks. */
  running_tasks: number;
  completed_tasks: number;
  failed_tasks: number;
  /** Requests of agents that wait for the Chairman's decision. */
  pending_approvals: number;
}

/** One line of the dashboard's Recent Activity feed (from the audit log and the tasks). */
export interface ActivityEvent {
  id: string;
  time: string;
  source: "audit" | "task";
  action: string;
  actor: string;
  agent_id: number | null;
  task_id: number | null;
  text: string;
  /** A path inside the app with the details, or null. */
  link: string | null;
  tone: "good" | "bad" | "warn" | "info" | "muted";
}

export interface UpazilaInput {
  name: string;
  description: string;
  icon: string;
  template_key: string | null;
}

export interface DeleteResult {
  deleted: boolean;
  upazilas: number;
  unions: number;
  wards: number;
  offices: number;
}

// ---- devices & sessions (DEV-APP-01) ----

export interface DeviceSession {
  id: number;
  /** "Chrome on Android"; "Unknown device" when it could not be recognised. */
  device: string;
  created_at: string;
  last_seen_at: string | null;
  expires_at: string;
  /** The session this browser is using. */
  current: boolean;
}

// ---- agents (M3) ----

export type Lifecycle = "active" | "paused" | "disabled";
export type RuntimeState = "idle" | "working" | "waiting" | "offline";

export interface AgentTemplate {
  id: number;
  key: string;
  name: string;
  role: string;
  description: string;
  avatar_key: string;
  default_instructions: string;
  default_tools: string[];
  default_permissions: string[];
}

export interface CatalogItem {
  key: string;
  label: string;
  description: string;
  /** A tool that always needs the Chairman's approval, or the permission such a tool requires. */
  sensitive: boolean;
  // tools only (from the central registry):
  risk?: "READ" | "WRITE" | "SENSITIVE" | null;
  /** false = registered, but it answers "not available yet". */
  available?: boolean;
  planned_for?: string;
  required_permission?: string | null;
}

export interface AgentOptions {
  tools: CatalogItem[];
  permissions: CatalogItem[];
  providers: string[];
  /** True since M4: every tool call is checked against the agent's tools and permissions. */
  enforced: boolean;
}

export interface AgentLocation {
  office: { id: number; name: string; kind: string };
  ward: { id: number; number: number; name: string } | null;
  union: { id: number; name: string } | null;
  upazila: { id: number; name: string } | null;
  /** "Study Upazila › Academic Management › Ward 1: Class Routine" */
  path: string;
}

export interface Agent {
  id: number;
  display_name: string;
  avatar_key: string;
  role: string;
  description: string;
  template_id: number | null;
  template_key: string | null;
  template_name: string | null;
  office_id: number | null;
  /** null = the agent's office was deleted. */
  location: AgentLocation | null;
  system_instructions: string;
  allowed_tools: string[];
  permissions: string[];
  provider: string;
  lifecycle: Lifecycle;
  runtime_state: RuntimeState;
  /** Computed by the server for every response: what the agent is doing right now. */
  activity: RuntimeState;
  /** The task it works on, or the one that waits for approval; null when idle or offline. */
  current_task_id: number | null;
  is_central_manager: boolean;
  /** True = it has tasks or messages, so it can only be disabled, not deleted. */
  has_history: boolean;
  created_at: string;
  updated_at: string;
  disabled_at: string | null;
}

export interface AgentInput {
  template_id: number;
  display_name: string;
  office_id: number;
  role?: string;
  description?: string;
  system_instructions?: string;
  allowed_tools?: string[];
  permissions?: string[];
  activate?: boolean;
}

export type AgentPatch = Partial<Omit<AgentInput, "template_id" | "activate">>;
export type AgentAction = "activate" | "pause" | "disable";

// ---- tasks (M3) ----

export type TaskStatus = "QUEUED" | "ASSIGNED" | "RUNNING" | "WAITING_APPROVAL" | "SUCCEEDED" | "FAILED" | "CANCELLED";
export type TaskPriority = "low" | "normal" | "high";

export interface AgentRef {
  id: number;
  display_name: string;
  role: string;
  avatar_key: string;
  /** The template the agent was made from; decides which robot it is drawn as. */
  template_key?: string | null;
  is_central_manager: boolean;
}

export interface Task {
  id: number;
  title: string;
  description: string;
  created_by: string;
  created_by_name: string;
  assigned_agent: AgentRef | null;
  parent_task_id: number | null;
  depth: number;
  /** request | delegated | scheduled | direct | reminder | general (held by the Central Manager) | daily_report | health_check */
  kind?: string;
  priority: TaskPriority;
  input: Record<string, unknown>;
  output: string | null;
  status: TaskStatus;
  child_count: number;
  /** An open approval request of this task or of a task below it; null = nothing waits for the Chairman. */
  pending_approval_id?: number | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
  /** When it is due (DEV-TASK-01: "remind me … tomorrow at 9am"); null = no due date. */
  due_at?: string | null;
  /** When the due reminder fired (DEV-TASK-02); null = not yet (or snoozed). */
  reminded_at?: string | null;
}

/** A reminder that fired and is still open (GET /api/tasks/reminders). */
export interface FiredReminder {
  id: number;
  title: string;
  due_at: string | null;
  reminded_at: string;
}

/** Held tasks (kept by the Central Manager, never run): only these can be marked done by hand. */
export const HELD_KINDS = ["reminder", "general"];

export function isHeldOpen(task: Pick<Task, "kind" | "status">): boolean {
  return HELD_KINDS.includes(task.kind ?? "") && task.status === "ASSIGNED";
}

/** What the Central Manager decided; stored with the delegation. */
export interface Routing {
  upazila_name?: string;
  matched_keywords?: string[];
  agent_id?: number;
  agent_name?: string;
  agent_role?: string;
  agent_path?: string;
  agent_matched_words?: string[];
  active_candidates?: number;
  method?: string;
}

export interface AgentMessage {
  id: number;
  sender: AgentRef | null;
  receiver: AgentRef | null;
  task_id: number;
  type: "delegation" | "result" | "info_request";
  payload: { routing?: Routing; status?: TaskStatus; output?: string | null; error?: string | null; [key: string]: unknown };
  created_at: string;
}

export interface TaskDetail extends Task {
  children: Task[];
  /** Messages of this task and of every task below it, oldest first. */
  messages: AgentMessage[];
}

// ---- approvals + audit log (M4) ----

export type ApprovalStatus = "PENDING" | "APPROVED" | "REJECTED" | "CANCELLED";

/** A request of an agent to use a SENSITIVE tool (docs/SPEC.md §8F). */
export interface Approval {
  id: number;
  status: ApprovalStatus;
  agent: AgentRef | null;
  /** "chairman": you asked yourself (for example deleting a document); there is no agent. */
  requested_by?: "agent" | "chairman";
  action: string;
  reason: string;
  tool_key: string;
  tool_name: string;
  expected_changes: string;
  risk_info: string;
  risk: string;
  args: Record<string, unknown>;
  task_id: number;
  task_title: string;
  task_status: TaskStatus | "";
  created_at: string;
  decided_at: string | null;
  /** "chairman:<username>", or "system" when the task ended before a decision. */
  decided_by: string | null;
  decision_note: string;
  executed_at: string | null;
  /** What happened after an approval. */
  result: string | null;
}

export interface AuditEntry {
  id: number;
  created_at: string;
  /** "chairman:<username>", "agent:<id>", "system" or "unknown user". */
  actor: string;
  action: string;
  agent_id: number | null;
  agent_name: string | null;
  task_id: number | null;
  tool_key: string | null;
  decision: string | null;
  summary: string;
  details: Record<string, unknown>;
}

export interface AuditPage {
  items: AuditEntry[];
  total: number;
  limit: number;
  offset: number;
  /** Every action that occurs in the log (for the filter). */
  actions: string[];
}

export interface AuditFilter {
  action?: string | null;
  agent_id?: number | null;
  task_id?: number | null;
  limit?: number;
  offset?: number;
}

// ---- memory + schedules (M4) ----

export type MemoryScope = "VILLAGE" | "UPAZILA" | "AGENT";

export interface MemoryEntry {
  id: number;
  scope: MemoryScope;
  upazila_id: number | null;
  upazila_name: string | null;
  agent_id: number | null;
  agent_name: string | null;
  title: string;
  content: string;
  /** Marked by the writer or recognised by the server; never allowed in VILLAGE memory. */
  contains_customer_data: boolean;
  created_by: string;
  updated_by: string;
  created_at: string;
  updated_at: string;
}

export interface MemoryInput {
  scope: MemoryScope;
  upazila_id?: number | null;
  agent_id?: number | null;
  title: string;
  content: string;
  contains_customer_data: boolean;
}

export interface Schedule {
  id: number;
  name: string;
  kind: "builtin" | "custom";
  builtin_key: string | null;
  /** Who gets the task; null for the built-in system schedules. */
  agent: AgentRef | null;
  request_text: string;
  trigger_type: "interval" | "daily";
  interval_minutes: number | null;
  daily_time: string | null;
  /** "every 10 minutes", "every day at 21:00", "every Monday at 08:00" */
  trigger_text: string;
  /** "reminder": a recurring reminder for the owner, made in the chat (DEV-WORK-03). */
  action?: "task" | "reminder";
  /** 0 = Monday: a daily schedule with a weekday runs once a week. */
  weekday?: number | null;
  paused: boolean;
  last_run_at: string | null;
  last_task_id: number | null;
  last_task_status: TaskStatus | null;
  /** null while paused or while the scheduler is not running. */
  next_run_at: string | null;
  created_at: string;
}

export interface SchedulesPage {
  scheduler_running: boolean;
  timezone: string;
  schedules: Schedule[];
}

export interface ScheduleInput {
  agent_id: number;
  request_text: string;
  trigger_type: "interval" | "daily";
  interval_minutes?: number;
  daily_time?: string;
}

// ---- village map (M5) ----

export type MapLevel = "village" | "upazila" | "union" | "ward";

export interface MapAgent {
  id: number;
  name: string;
  role: string;
  template_key: string | null;
  activity: RuntimeState;
  current_task_id: number | null;
}

export interface MapTarget {
  level: MapLevel;
  id: number | null;
}

export interface MapBuilding {
  id: number;
  type: "central" | "upazila" | "union" | "ward";
  name: string;
  detail: string;
  child_count: number;
  /** "Unions", "Wards" or "Agents". */
  child_label: string;
  /** Agents working in this building or below it. */
  agent_count: number;
  active_tasks: number;
  /** The first few of them, to draw. */
  agents: MapAgent[];
  /** Where a click leads; null when there is nothing below. */
  target: MapTarget | null;
}

/** One level of the village (GET /api/map). */
export interface MapView {
  level: MapLevel;
  id: number | null;
  name: string;
  breadcrumb: Array<MapTarget & { label: string }>;
  parent: MapTarget | null;
  buildings: MapBuilding[];
  /** Ward level: the Office whose workspaces are shown, and everyone working in it. */
  office_name: string | null;
  agents: MapAgent[];
  agent_count: number;
  active_tasks: number;
}

function query(params: Record<string, string | number | boolean | null | undefined>): string {
  const parts = Object.entries(params)
    .filter(([, value]) => value !== null && value !== undefined && value !== "")
    .map(([key, value]) => `${key}=${encodeURIComponent(String(value))}`);
  return parts.length ? `?${parts.join("&")}` : "";
}

export type ExtractStatus = "pending" | "ok" | "empty" | "failed";

export interface DocumentEntry {
  id: number;
  title: string;
  original_filename: string;
  mime: string;
  ext: "pdf" | "docx" | "txt" | "md";
  size_bytes: number;
  sha256: string;
  upazila: { id: number; name: string } | null;
  office: { id: number; name: string } | null;
  extract_status: ExtractStatus;
  extract_error: string | null;
  page_count: number | null;
  text_chars: number | null;
  uploaded_by: string;
  created_at: string;
  /** An open delete request (Approval Center), if any. */
  delete_approval_id: number | null;
}

export interface DocumentUpload {
  file: File;
  title?: string;
  upazila_id?: number | null;
  office_id?: number | null;
}

export interface DeleteRequested {
  status: "pending_approval";
  approval_id: number;
  task_id: number;
}

/** Same limit as the backend (documents.MAX_DOCUMENT_BYTES). */
export const MAX_DOCUMENT_BYTES = 20 * 1024 * 1024;
export const DOCUMENT_EXTENSIONS = [".pdf", ".docx", ".txt", ".md"] as const;

// ---- chat (M6 Chat) ----

export type ChatRole = "user" | "assistant" | "system";

export interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  conversation_id: number;
  role: ChatRole;
  content: string;
  /** Who answered: "demo" or "ollama" (D-AI-01). null for the user's own messages. */
  provider: string | null;
  /** The Ollama model that answered (for the badge); null otherwise. */
  model?: string | null;
  agent_id: number | null;
  task_id: number | null;
  created_at: string;
  /** DEV-M9-C: the owner's 👍 (1) / 👎 (-1) on an assistant answer; null = none. */
  rating?: number | null;
}

export interface ChatSearchHit {
  conversation_id: number;
  title: string;
  /** null = the conversation's title matched. */
  message_id: number | null;
  snippet: string;
  created_at: string;
}

export interface ChatDone {
  message_id: number;
  user_message_id: number;
  provider: string;
  /** The Ollama model that answered; null for Demo. */
  model?: string | null;
  task_id: number | null;
  /** Why the AI brain could not answer (the reply then came from Demo), if so. */
  notice?: string | null;
}

export interface ChatStreamHandlers {
  onToken: (text: string) => void;
  onDone: (done: ChatDone) => void;
  onError: (detail: string) => void;
}

// ---- AI brain (D-AI-01 revised: Demo or a local Ollama model) ----

export type BrainChoice = "demo" | "ollama";

export interface AiProviderInfo {
  id: string;
  label: string;
  /** false: not built yet (Claude API). */
  enabled: boolean;
  /** Tested with real credentials. */
  tested: boolean;
}

export interface OllamaInfo {
  model: string;
  badge: string;
  /** Fixed: http://127.0.0.1:11434 (this PC only). */
  base_url: string;
  num_ctx: number;
  max_answer_tokens: number;
  keep_alive: string;
  history_messages: number;
  timeout_seconds: number;
}

export interface AiSettings {
  brain: BrainChoice;
  providers: AiProviderInfo[];
  ollama: OllamaInfo;
}

export interface OllamaModels {
  models: string[];
  /** Plain words when Ollama could not be asked. */
  error: string | null;
}

export interface AiTestResult {
  ok: boolean;
  message: string;
  kind: string;
  /** Seconds the real call took; null when it failed. */
  seconds: number | null;
}

export class ApiError extends Error {
  readonly status: number;
  /** Server-side validation messages keyed by field name (e.g. "password"). */
  readonly fieldErrors: Record<string, string>;

  constructor(status: number, message: string, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

let unauthorizedHandler: (() => void) | null = null;

/** Registered by the session layer: called whenever a protected call returns 401. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

interface ValidationItem {
  loc?: unknown[];
  msg?: string;
}

function parseError(status: number, data: unknown): ApiError {
  const detail = (data as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") {
    return new ApiError(status, detail);
  }
  if (Array.isArray(detail)) {
    const fieldErrors: Record<string, string> = {};
    const messages: string[] = [];
    for (const item of detail as ValidationItem[]) {
      const message = (item.msg ?? "Invalid value").replace(/^Value error, /, "");
      const field = item.loc?.[item.loc.length - 1];
      if (typeof field === "string" && field !== "body") {
        fieldErrors[field] ??= message;
        messages.push(`${field}: ${message}`);
      } else {
        messages.push(message);
      }
    }
    return new ApiError(status, messages.join("; ") || "The server rejected the request.", fieldErrors);
  }
  return new ApiError(status, `Request failed (HTTP ${status}).`);
}

interface RequestOptions {
  /** Login failures are 401 too, but must not trigger the "session expired" redirect. */
  skipUnauthorizedHandler?: boolean;
}

// ---- reachability (DEV-UI-02): after a network failure, the first answer from the server tells
// listeners the connection is back, so pages can drop their "Cannot reach…" banners.
let unreachable = false;
const reachedListeners = new Set<() => void>();

function markUnreachable(): void {
  unreachable = true;
}

function markReached(): void {
  if (!unreachable) return;
  unreachable = false;
  reachedListeners.forEach((listener) => listener());
}

/** Called once each time the server answers again after a "Cannot reach…" failure. */
export function onServerReached(listener: () => void): () => void {
  reachedListeners.add(listener);
  return () => reachedListeners.delete(listener);
}

/** True for the error thrown when the server could not be reached at all. */
export function isConnectionError(cause: unknown): boolean {
  return cause instanceof ApiError && cause.status === 0;
}

/** Tests. */
export function resetReachability(): void {
  unreachable = false;
  reachedListeners.clear();
}

async function request<T>(method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE", path: string, body?: unknown, options: RequestOptions = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      credentials: "include",
      headers: body === undefined ? { Accept: "application/json" } : { Accept: "application/json", "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    markUnreachable();
    throw new ApiError(0, "Cannot reach the Village server. Is it running? (./village status)");
  }

  markReached();
  let data: unknown = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    if (response.status === 401 && !options.skipUnauthorizedHandler) {
      unauthorizedHandler?.();
    }
    throw parseError(response.status, data);
  }
  return data as T;
}

/** Multipart upload (the JSON `request` helper cannot send files). */
async function uploadDocument(input: DocumentUpload): Promise<DocumentEntry> {
  const form = new FormData();
  form.append("file", input.file, input.file.name);
  if (input.title?.trim()) form.append("title", input.title.trim());
  if (input.upazila_id != null) form.append("upazila_id", String(input.upazila_id));
  if (input.office_id != null) form.append("office_id", String(input.office_id));
  let response: Response;
  try {
    response = await fetch("/api/documents", { method: "POST", credentials: "include", headers: { Accept: "application/json" }, body: form });
  } catch {
    markUnreachable();
    throw new ApiError(0, "Cannot reach the Village server. Is it running? (./village status)");
  }
  markReached();
  let data: unknown = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    if (response.status === 401) unauthorizedHandler?.();
    throw parseError(response.status, data);
  }
  return data as DocumentEntry;
}

/**
 * Send a chat message and read the answer as it streams (D-V2-02): `event: token` pieces, then
 * `event: done` — or `event: error`. Aborting `signal` (the Stop button) ends the request; the
 * server keeps the part that was sent. Throws ApiError when the request itself is refused.
 */
async function streamChat(conversationId: number, content: string, handlers: ChatStreamHandlers, signal?: AbortSignal): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`/api/chat/conversations/${conversationId}/messages`, {
      method: "POST",
      credentials: "include",
      headers: { Accept: "text/event-stream", "Content-Type": "application/json" },
      body: JSON.stringify({ content }),
      signal,
    });
  } catch (cause) {
    if (signal?.aborted) return;
    void cause;
    markUnreachable();
    throw new ApiError(0, "Cannot reach the Village server. Is it running? (./village status)");
  }
  markReached();
  if (!response.ok) {
    let data: unknown = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }
    if (response.status === 401) unauthorizedHandler?.();
    throw parseError(response.status, data);
  }
  if (!response.body) {
    handlers.onError("The answer could not be read.");
    return;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finished = false;
  const handle = (block: string) => {
    let name = "message";
    let data = "";
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) name = line.slice(6).trim();
      else if (line.startsWith("data:")) data += line.slice(5).trimStart();
    }
    if (!data) return;
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(data) as Record<string, unknown>;
    } catch {
      return;
    }
    if (name === "token" && typeof parsed.text === "string") handlers.onToken(parsed.text);
    else if (name === "done") {
      finished = true;
      handlers.onDone(parsed as unknown as ChatDone);
    } else if (name === "error") {
      finished = true;
      handlers.onError(typeof parsed.detail === "string" ? parsed.detail : "The answer could not be completed.");
    }
  };
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let at: number;
      while ((at = buffer.indexOf("\n\n")) >= 0) {
        handle(buffer.slice(0, at));
        buffer = buffer.slice(at + 2);
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) handle(buffer);
  } catch (cause) {
    if (signal?.aborted) return;
    void cause;
    if (!finished) handlers.onError("The connection was lost before the answer was complete.");
    return;
  }
  if (!finished && !signal?.aborted) handlers.onError("The answer ended early.");
}

/** The owner's interface preferences (DEV-UX-02). */
export interface Preferences {
  /** Show pages and options that are not built yet ("Coming in M<n>"). Off by default. */
  show_upcoming: boolean;
  /** DEV-M9-A: post the daily brief in the chat (on by default) … */
  brief_on: boolean;
  /** … at this time, "HH:MM" in the village's timezone (default 08:00). */
  brief_time: string;
}

export const api = {
  health: () => request<Health>("GET", "/api/health"),
  setupStatus: () => request<SetupStatus>("GET", "/api/setup/status"),
  setup: (payload: SetupPayload) => request<SetupResult>("POST", "/api/setup", payload),
  login: (username: string, password: string) =>
    request<User>("POST", "/api/auth/login", { username, password }, { skipUnauthorizedHandler: true }),
  logout: () => request<{ ok: boolean }>("POST", "/api/auth/logout"),
  me: () => request<User>("GET", "/api/auth/me"),
  village: () => request<Village>("GET", "/api/village"),

  // devices & sessions
  sessions: () => request<DeviceSession[]>("GET", "/api/auth/sessions"),
  revokeSession: (id: number) => request<{ revoked: number }>("POST", `/api/auth/sessions/${id}/revoke`),
  revokeOtherSessions: () => request<{ revoked: number }>("POST", "/api/auth/sessions/revoke-others"),

  // organization
  orgTree: () => request<OrgTree>("GET", "/api/org/tree"),
  statsOverview: () => request<OverviewStats>("GET", "/api/stats/overview"),
  villageMap: (level: MapLevel = "village", id: number | null = null) => request<MapView>("GET", `/api/map${query({ level, id })}`),
  recentActivity: (limit = 20) => request<ActivityEvent[]>("GET", `/api/activity/recent?limit=${limit}`),
  createUpazila: (input: UpazilaInput) => request<unknown>("POST", "/api/upazilas", input),
  updateUpazila: (id: number, patch: Partial<UpazilaInput>) => request<unknown>("PATCH", `/api/upazilas/${id}`, patch),
  deleteUpazila: (id: number, confirmName: string) =>
    request<DeleteResult>("DELETE", `/api/upazilas/${id}`, { confirm_name: confirmName }),
  createStandardUpazilas: () => request<StandardUpazilasResult>("POST", "/api/upazilas/standard"),
  previewStandardStructure: (id: number) =>
    request<GenerateResult>("GET", `/api/upazilas/${id}/generate-standard/preview`),
  generateStandardStructure: (id: number) => request<GenerateResult>("POST", `/api/upazilas/${id}/generate-standard`),
  createUnion: (upazilaId: number, input: { name: string; description: string }) =>
    request<unknown>("POST", `/api/upazilas/${upazilaId}/unions`, input),
  updateUnion: (id: number, patch: { name?: string; description?: string }) =>
    request<unknown>("PATCH", `/api/unions/${id}`, patch),
  deleteUnion: (id: number, confirmName: string) =>
    request<DeleteResult>("DELETE", `/api/unions/${id}`, { confirm_name: confirmName }),
  createWard: (unionId: number) => request<TreeWard>("POST", `/api/unions/${unionId}/wards`, {}),
  updateWard: (id: number, patch: { name?: string; responsibility?: string }) =>
    request<unknown>("PATCH", `/api/wards/${id}`, patch),
  deleteWard: (id: number, confirmName: string) =>
    request<DeleteResult>("DELETE", `/api/wards/${id}`, { confirm_name: confirmName }),
  updateOffice: (id: number, patch: { name?: string; description?: string }) =>
    request<Office>("PATCH", `/api/offices/${id}`, patch),

  // templates (edits affect future generation only)
  templates: () => request<Template[]>("GET", "/api/templates"),
  updateTemplate: (key: string, patch: { name?: string; description?: string }) =>
    request<Template>("PATCH", `/api/templates/${encodeURIComponent(key)}`, patch),
  updateUnionTemplate: (id: number, name: string) =>
    request<UnionTemplate>("PATCH", `/api/templates/unions/${id}`, { name }),
  replaceWardTemplates: (key: string, wards: { name: string; responsibility: string }[]) =>
    request<Template>("PUT", `/api/templates/${encodeURIComponent(key)}/wards`, { wards }),
  updateWardTemplate: (id: number, patch: { name?: string; responsibility?: string }) =>
    request<WardTemplate>("PATCH", `/api/templates/wards/${id}`, patch),

  // agents
  agentTemplates: () => request<AgentTemplate[]>("GET", "/api/agent-templates"),
  agentOptions: () => request<AgentOptions>("GET", "/api/agent-options"),
  agents: (filter: { upazila_id?: number | null; office_id?: number | null; lifecycle?: Lifecycle | null } = {}) =>
    request<Agent[]>("GET", `/api/agents${query(filter)}`),
  agent: (id: number) => request<Agent>("GET", `/api/agents/${id}`),
  createAgent: (input: AgentInput) => request<Agent>("POST", "/api/agents", input),
  updateAgent: (id: number, patch: AgentPatch) => request<Agent>("PATCH", `/api/agents/${id}`, patch),
  agentAction: (id: number, action: AgentAction) => request<Agent>("POST", `/api/agents/${id}/${action}`),
  deleteAgent: (id: number, confirmName: string) =>
    request<{ deleted: boolean }>("DELETE", `/api/agents/${id}`, { confirm_name: confirmName }),

  // tasks
  tasks: (filter: { status?: TaskStatus | null; agent_id?: number | null; top_level?: boolean; limit?: number } = {}) =>
    request<Task[]>("GET", `/api/tasks${query(filter)}`),
  task: (id: number) => request<TaskDetail>("GET", `/api/tasks/${id}`),
  createTask: (input: { title: string; description: string; priority: TaskPriority }) =>
    request<Task>("POST", "/api/tasks", input),
  cancelTask: (id: number) => request<TaskDetail>("POST", `/api/tasks/${id}/cancel`),
  /** DEV-WORK-04: a new attempt of a FAILED task (same input, linked to the old one). */
  retryTask: (id: number) => request<TaskDetail>("POST", `/api/tasks/${id}/retry`),
  markTaskDone: (id: number) => request<TaskDetail>("POST", `/api/tasks/${id}/done`),
  snoozeTask: (id: number, minutes = 10) => request<TaskDetail>("POST", `/api/tasks/${id}/snooze`, { minutes }),
  firedReminders: () => request<FiredReminder[]>("GET", "/api/tasks/reminders"),

  // tools, approvals, audit log
  tools: () => request<CatalogItem[]>("GET", "/api/tools"),
  approvals: (status?: ApprovalStatus | null) => request<Approval[]>("GET", `/api/approvals${query({ status })}`),
  approval: (id: number) => request<Approval>("GET", `/api/approvals/${id}`),
  pendingApprovalCount: () => request<{ pending: number }>("GET", "/api/approvals/pending-count"),
  decideApproval: (id: number, decision: "approve" | "reject", note: string) =>
    request<Approval>("POST", `/api/approvals/${id}/${decision}`, { note }),
  audit: (filter: AuditFilter = {}) => request<AuditPage>("GET", `/api/audit${query({ ...filter })}`),

  // memory
  memory: (filter: { scope?: MemoryScope | null; upazila_id?: number | null; agent_id?: number | null } = {}) =>
    request<MemoryEntry[]>("GET", `/api/memory${query(filter)}`),
  createMemory: (input: MemoryInput) => request<MemoryEntry>("POST", "/api/memory", input),
  updateMemory: (id: number, patch: { title?: string; content?: string; contains_customer_data?: boolean }) =>
    request<MemoryEntry>("PATCH", `/api/memory/${id}`, patch),
  deleteMemory: (id: number) => request<{ deleted: boolean }>("DELETE", `/api/memory/${id}`),

  // schedules
  schedules: () => request<SchedulesPage>("GET", "/api/schedules"),
  createSchedule: (input: ScheduleInput) => request<Schedule>("POST", "/api/schedules", input),
  scheduleAction: (id: number, action: "pause" | "resume") => request<Schedule>("POST", `/api/schedules/${id}/${action}`),
  deleteSchedule: (id: number) => request<{ deleted: boolean }>("DELETE", `/api/schedules/${id}`),

  // documents (M6)
  documents: (filter: { upazila_id?: number | null; office_id?: number | null } = {}) =>
    request<DocumentEntry[]>("GET", `/api/documents${query(filter)}`),
  uploadDocument,
  deleteDocument: (id: number) => request<DeleteRequested>("DELETE", `/api/documents/${id}`),
  documentDownloadUrl: (id: number) => `/api/documents/${id}/download`,

  // chat (M6 Chat)
  conversations: () => request<Conversation[]>("GET", "/api/chat/conversations"),
  createConversation: (title?: string) =>
    request<Conversation>("POST", "/api/chat/conversations", title ? { title } : {}),
  renameConversation: (id: number, title: string) =>
    request<Conversation>("PATCH", `/api/chat/conversations/${id}`, { title }),
  deleteConversation: (id: number) => request<null>("DELETE", `/api/chat/conversations/${id}`),
  chatMessages: (id: number) => request<ChatMessage[]>("GET", `/api/chat/conversations/${id}/messages`),
  searchChats: (q: string) => request<ChatSearchHit[]>("GET", `/api/chat/search${query({ q })}`),
  streamChat,

  // AI brain (M7)
  aiSettings: () => request<AiSettings>("GET", "/api/ai/settings"),
  preferences: () => request<Preferences>("GET", "/api/preferences"),
  // feedback (DEV-M9-C)
  rate: (target: "chat_message" | "task", targetId: number, rating: 1 | -1 | 0) =>
    request<{ target: string; target_id: number; rating: number | null }>("PUT", "/api/feedback", { target, target_id: targetId, rating }),
  taskRating: (taskId: number) => request<{ rating: number | null }>("GET", `/api/feedback/task/${taskId}`),
  addIdea: (text: string) => request<{ id: number; text: string; created_at: string }>("POST", "/api/feedback/ideas", { text }),
  setPreferences: (change: Partial<Preferences>) => request<Preferences>("PUT", "/api/preferences", change),
  setBrain: (brain: BrainChoice) => request<AiSettings>("PUT", "/api/ai/brain", { brain }),
  setOllamaModel: (model: string) => request<AiSettings>("PUT", "/api/ai/ollama-model", { model }),
  ollamaModels: () => request<OllamaModels>("GET", "/api/ai/ollama-models"),
  testAi: () => request<AiTestResult>("POST", "/api/ai/test"),
};

/** A message fit for the user from anything a failed call can throw. */
export function errorMessage(cause: unknown, fallback = "Something went wrong."): string {
  return cause instanceof Error && cause.message ? cause.message : fallback;
}
