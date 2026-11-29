import { vi } from "vitest";

import type {
  AiSettings,
  Agent,
  AgentOptions,
  AgentTemplate,
  Approval,
  AuditEntry,
  AuditPage,
  Health,
  OrgTree,
  OverviewStats,
  Task,
  TaskDetail,
  Template,
  TreeUnion,
  TreeUpazila,
  User,
  Village,
} from "../api";

interface MockReply {
  status?: number;
  body: unknown;
  /** A ready-made Response (for example a text/event-stream); `body` is then ignored. */
  raw?: Response;
}
type MockRoute = MockReply | ((init: RequestInit | undefined) => MockReply);

export interface RecordedCall {
  key: string;
  init: RequestInit | undefined;
  json: unknown;
}

/**
 * Replace global fetch. Routes are keyed by "METHOD /path". An unexpected request
 * throws, so a test can never silently hit an endpoint it did not declare.
 */
export function mockFetch(routes: Record<string, MockRoute>) {
  const calls: RecordedCall[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const key = `${init?.method ?? "GET"} ${String(input)}`;
    const route = routes[key];
    if (route === undefined) {
      throw new Error(`Unexpected fetch: ${key}`);
    }
    calls.push({ key, init, json: typeof init?.body === "string" ? JSON.parse(init.body) : undefined });
    const reply = typeof route === "function" ? route(init) : route;
    if (reply.raw) return reply.raw;
    return new Response(reply.status === 204 ? null : JSON.stringify(reply.body), {
      status: reply.status ?? 200,
      headers: { "Content-Type": "application/json" },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return { fetchMock, calls, callsTo: (key: string) => calls.filter((call) => call.key === key) };
}

/**
 * A stand-in for the browser's EventSource (GET /api/events). It opens by itself in the next
 * tick unless `autoOpen` is false. The static helpers act on the newest stream that is still open.
 */
export class MockEventSource {
  static instances: MockEventSource[] = [];
  static autoOpen = true;

  static reset(): void {
    MockEventSource.instances = [];
    MockEventSource.autoOpen = true;
  }
  /** Streams that were opened and not closed. The app must never hold more than one. */
  static get active(): MockEventSource[] {
    return MockEventSource.instances.filter((stream) => !stream.closed);
  }
  static get current(): MockEventSource {
    const stream = MockEventSource.active.at(-1);
    if (!stream) throw new Error("No open EventSource");
    return stream;
  }
  /** The server says: this topic changed. */
  static hint(topic: string): void {
    MockEventSource.current.hint(topic);
  }
  /** The connection drops (or the server refuses it). */
  static fail(): void {
    MockEventSource.current.fail();
  }

  readonly url: string;
  closed = false;
  opened = false;
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;

  constructor(url: string | URL) {
    this.url = String(url);
    MockEventSource.instances.push(this);
    if (MockEventSource.autoOpen) queueMicrotask(() => this.open());
  }
  open(): void {
    if (this.closed || this.opened) return;
    this.opened = true;
    this.onopen?.(new Event("open"));
  }
  hint(topic: string): void {
    this.send(JSON.stringify({ topic }));
  }
  send(data: string): void {
    if (!this.closed) this.onmessage?.(new MessageEvent("message", { data }));
  }
  fail(): void {
    if (!this.closed) this.onerror?.(new Event("error"));
  }
  close(): void {
    this.closed = true;
  }
}

export const VILLAGE: Village = {
  id: 1,
  name: "Shantipur",
  chairman_name: "Riyan",
  timezone: "Asia/Dhaka",
  ai_mode: "demo",
  ollama_url: null,
  default_structure: "standard",
  created_at: "2026-11-11T20:00:00Z",
  anthropic_key_configured: false,
};

export const USER: User = { username: "chairman", last_login_at: "2026-11-11T20:00:00Z" };

export const HEALTH: Health = {
  status: "ok",
  version: "9.9.9-test",
  db_ok: true,
  journal_mode: "wal",
  demo_mode: true,
  setup_completed: true,
};

export const STATS: OverviewStats = {
  upazilas: 2, unions: 5, wards: 45, offices: 46, ward_offices: 45, agents: 1, active_agents: 1,
  running_tasks: 0, completed_tasks: 0, failed_tasks: 0, pending_approvals: 0,
};
/** The request the overview makes for its feed. */
export const ACTIVITY_ROUTE = "GET /api/activity/recent?limit=20";

export const STUDY_UNIONS = [
  "Academic Management",
  "Course Learning",
  "Exam Preparation",
  "Research Paper Learning",
  "Academic Documentation",
];

export const STUDY_WARDS = [
  "Class Routine",
  "Assignment & Deadline",
  "Exam Preparation",
  "Learning Materials",
  "Note Making",
  "Course Tutor",
  "Academic Progress",
  "Study Planning",
  "Daily Academic Reporting",
];

export const TEMPLATES: Template[] = [
  {
    key: "study",
    name: "Study Upazila",
    description: "",
    icon: "graduation-cap",
    sort_order: 1,
    unions: STUDY_UNIONS.map((name, index) => ({ id: index + 1, name, sort_order: index + 1 })),
    wards: STUDY_WARDS.map((name, index) => ({ id: index + 1, number: index + 1, name, responsibility: name })),
    max_wards: 9,
  },
  {
    key: "business",
    name: "Business Upazila",
    description: "",
    icon: "store",
    sort_order: 2,
    unions: [{ id: 6, name: "Business Strategy", sort_order: 1 }],
    wards: [{ id: 10, number: 1, name: "Ward 1", responsibility: "" }],
    max_wards: 9,
  },
];

/** Union 11, 12, … with wards 111…119, 121…129, each ward with its office. */
function studyUnion(index: number, name: string): TreeUnion {
  const id = 11 + index;
  return {
    id,
    name,
    description: "",
    counts: { wards: STUDY_WARDS.length, offices: STUDY_WARDS.length },
    wards: STUDY_WARDS.map((wardName, wardIndex) => {
      const wardId = id * 10 + wardIndex + 1;
      return {
        id: wardId,
        number: wardIndex + 1,
        name: wardName,
        responsibility: wardName,
        office: { id: wardId + 1000, kind: "ward", ward_id: wardId, name: `${wardName} Office`, description: "" },
      };
    }),
  };
}

export const STUDY_EMPTY: TreeUpazila = {
  id: 1,
  name: "Study Upazila",
  description: "",
  icon: "graduation-cap",
  template_key: "study",
  counts: { unions: 0, wards: 0, offices: 0 },
  unions: [],
};

export const STUDY_FULL: TreeUpazila = {
  ...STUDY_EMPTY,
  counts: { unions: 5, wards: 45, offices: 45 },
  unions: STUDY_UNIONS.map((name, index) => studyUnion(index, name)),
};

/** STUDY_FULL, but its first Union (id 11) has only 8 wards (Ward 9 was deleted). */
export const STUDY_EIGHT_WARDS: TreeUpazila = {
  ...STUDY_FULL,
  counts: { unions: 5, wards: 44, offices: 44 },
  unions: STUDY_FULL.unions.map((union, index) =>
    index === 0 ? { ...union, counts: { wards: 8, offices: 8 }, wards: union.wards.slice(0, 8) } : union,
  ),
};

export const GARDEN: TreeUpazila = {
  id: 2,
  name: "Garden",
  description: "Plants and trees",
  icon: "",
  template_key: null,
  counts: { unions: 0, wards: 0, offices: 0 },
  unions: [],
};

export function makeTree(upazilas: TreeUpazila[]): OrgTree {
  return {
    village: { id: 1, name: "Shantipur" },
    central_office: { id: 1, kind: "central", ward_id: null, name: "Central Administration", description: "" },
    counts: {
      unions: upazilas.reduce((sum, upazila) => sum + upazila.counts.unions, 0),
      wards: upazilas.reduce((sum, upazila) => sum + upazila.counts.wards, 0),
      offices: upazilas.reduce((sum, upazila) => sum + upazila.counts.offices, 0),
    },
    upazila_count: upazilas.length,
    max_wards_per_union: 9,
    upazilas,
  };
}

// ---------------------------------------------------------------- agents + tasks (M3)

export const AGENT_TEMPLATES: AgentTemplate[] = [
  {
    id: 1,
    key: "village_manager",
    name: "Village Manager",
    role: "Village Manager",
    description: "Routes requests.",
    avatar_key: "manager",
    default_instructions: "Route every request.",
    default_tools: ["task.create_child"],
    default_permissions: ["delegate_tasks"],
  },
  {
    id: 4,
    key: "study_assistant",
    name: "Study Assistant",
    role: "Study Assistant",
    description: "Helps with study planning and exam preparation.",
    avatar_key: "student",
    default_instructions: "You are a study assistant.",
    default_tools: ["document.read", "calendar.read"],
    default_permissions: ["read_upazila_memory"],
  },
];

export const AGENT_OPTIONS: AgentOptions = {
  tools: [
    { key: "document.read", label: "Read permitted documents", description: "Read documents.", sensitive: false, risk: "READ", available: false, planned_for: "M6" },
    { key: "calendar.read", label: "Read calendar", description: "Read the calendar.", sensitive: false },
    { key: "task.create_child", label: "Create task", description: "Create a task.", sensitive: false, risk: "WRITE", available: true, required_permission: "delegate_tasks" },
  ],
  permissions: [
    { key: "read_upazila_memory", label: "Read Upazila memory", description: "Read its Upazila's knowledge.", sensitive: false },
    { key: "delegate_tasks", label: "Delegate tasks", description: "Hand work to other agents.", sensitive: false },
    { key: "spend_money", label: "Spend money", description: "Make purchases.", sensitive: true },
  ],
  providers: ["demo"],
  enforced: true,
};

export const CENTRAL_MANAGER: Agent = {
  id: 1,
  display_name: "Central Manager",
  avatar_key: "manager",
  role: "Village Manager",
  description: "Routes requests.",
  template_id: 1,
  template_key: "village_manager",
  template_name: "Village Manager",
  office_id: 1,
  location: { office: { id: 1, name: "Central Administration", kind: "central" }, ward: null, union: null, upazila: null, path: "Central Administration" },
  system_instructions: "Route every request.",
  allowed_tools: ["task.create_child"],
  permissions: ["delegate_tasks"],
  provider: "demo",
  lifecycle: "active",
  activity: "idle",
  current_task_id: null,
  runtime_state: "idle",
  is_central_manager: true,
  has_history: false,
  created_at: "2026-11-15T10:00:00Z",
  updated_at: "2026-11-15T10:00:00Z",
  disabled_at: null,
};

/** Mina works in the office of ward 111 (Study Upazila › Academic Management › Ward 1). */
export const MINA: Agent = {
  ...CENTRAL_MANAGER,
  id: 2,
  display_name: "Mina",
  avatar_key: "student",
  role: "Study Assistant",
  description: "Helps with study planning and exam preparation.",
  template_id: 4,
  template_key: "study_assistant",
  template_name: "Study Assistant",
  office_id: 1111,
  location: {
    office: { id: 1111, name: "Class Routine Office", kind: "ward" },
    ward: { id: 111, number: 1, name: "Class Routine" },
    union: { id: 11, name: "Academic Management" },
    upazila: { id: 1, name: "Study Upazila" },
    path: "Study Upazila › Academic Management › Ward 1: Class Routine",
  },
  system_instructions: "You are a study assistant.",
  allowed_tools: ["document.read", "calendar.read"],
  permissions: ["read_upazila_memory"],
  is_central_manager: false,
};

const MANAGER_REF = { id: 1, display_name: "Central Manager", role: "Village Manager", avatar_key: "manager", template_key: "village_manager", is_central_manager: true };
const MINA_REF = { id: 2, display_name: "Mina", role: "Study Assistant", avatar_key: "student", template_key: "study_assistant", is_central_manager: false };

export function makeTask(overrides: Partial<Task> = {}): Task {
  return {
    id: 1,
    title: "help me prepare for my exam",
    description: "",
    created_by: "chairman",
    created_by_name: "chairman",
    assigned_agent: null,
    parent_task_id: null,
    depth: 0,
    priority: "normal",
    input: {},
    output: null,
    status: "QUEUED",
    child_count: 0,
    created_at: "2026-11-15T10:00:00Z",
    started_at: null,
    completed_at: null,
    error: null,
    ...overrides,
  };
}

/** A finished request: routed to Study Upazila, answered by Mina, reported by the Central Manager. */
export const DONE_TASK: TaskDetail = {
  ...makeTask({
    status: "SUCCEEDED",
    assigned_agent: MANAGER_REF,
    child_count: 1,
    output: "[Demo] Central Manager report\nRequest: help me prepare for my exam",
    started_at: "2026-11-15T10:00:01Z",
    completed_at: "2026-11-15T10:00:03Z",
  }),
  children: [
    makeTask({
      id: 2,
      parent_task_id: 1,
      depth: 1,
      created_by: "agent:1",
      created_by_name: "Central Manager",
      assigned_agent: MINA_REF,
      status: "SUCCEEDED",
      output: "[Demo] Mina (Study Assistant)\nThis is a Demo Mode reply.",
      started_at: "2026-11-15T10:00:01Z",
      completed_at: "2026-11-15T10:00:02Z",
    }),
  ],
  messages: [
    {
      id: 1,
      sender: MANAGER_REF,
      receiver: MINA_REF,
      task_id: 2,
      type: "delegation",
      payload: {
        parent_task_id: 1,
        routing: {
          upazila_name: "Study Upazila",
          matched_keywords: ["exam"],
          agent_id: 2,
          agent_name: "Mina",
          agent_role: "Study Assistant",
          agent_path: "Study Upazila › Academic Management › Ward 1: Class Routine",
          active_candidates: 1,
          method: "demo keyword routing",
        },
      },
      created_at: "2026-11-15T10:00:01Z",
    },
    {
      id: 2,
      sender: MINA_REF,
      receiver: MANAGER_REF,
      task_id: 2,
      type: "result",
      payload: { parent_task_id: 1, status: "SUCCEEDED", output: "[Demo] Mina (Study Assistant)" },
      created_at: "2026-11-15T10:00:02Z",
    },
  ],
};

// ---- M4: approvals + audit log ----

export function makeApproval(overrides: Partial<Approval> = {}): Approval {
  return {
    id: 7,
    status: "PENDING",
    agent: { id: 3, display_name: "Sumi", role: "Customer Support Agent", avatar_key: "support", is_central_manager: false },
    action: "Send a message to customer: “Your order is ready.”",
    reason: "The request says: “send message to customer”",
    tool_key: "message.send_external",
    tool_name: "Send external message",
    expected_changes: "Once a connector exists, customer would receive this message. Today nothing leaves this PC: an approval is only recorded.",
    risk_info: "External message. It cannot be taken back once sent.",
    risk: "SENSITIVE",
    args: { recipient: "customer", channel: "message", body: "Your order is ready." },
    task_id: 12,
    task_title: "send message to customer",
    task_status: "WAITING_APPROVAL",
    created_at: "2026-11-16T10:00:00Z",
    decided_at: null,
    decided_by: null,
    decision_note: "",
    executed_at: null,
    result: null,
    ...overrides,
  };
}

export function makeAuditEntry(overrides: Partial<AuditEntry> = {}): AuditEntry {
  return {
    id: 1,
    created_at: "2026-11-16T10:00:00Z",
    actor: "agent:3",
    action: "tool.denied",
    agent_id: 3,
    agent_name: "Sumi",
    task_id: 12,
    tool_key: "org.read",
    decision: "denied",
    summary: "The tool 'Read the organisation' is not assigned to 'Sumi'.",
    details: {},
    ...overrides,
  };
}

export function makeAuditPage(items: AuditEntry[], overrides: Partial<AuditPage> = {}): AuditPage {
  return {
    items,
    total: items.length,
    limit: 50,
    offset: 0,
    actions: Array.from(new Set(items.map((item) => item.action))).sort(),
    ...overrides,
  };
}

/**
 * A text/event-stream response the test feeds piece by piece (the chat answer, D-V2-02).
 * Aborting the request's signal fails the stream like a real browser does.
 */
export function sseResponse(signal?: AbortSignal | null) {
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      controller = c;
    },
  });
  let closed = false;
  signal?.addEventListener("abort", () => {
    if (closed) return;
    closed = true;
    controller.error(new DOMException("The operation was aborted.", "AbortError"));
  });
  return {
    response: new Response(stream, { status: 200, headers: { "Content-Type": "text/event-stream" } }),
    send(event: string, data: unknown) {
      if (!closed) controller.enqueue(encoder.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`));
    },
    close() {
      if (closed) return;
      closed = true;
      controller.close();
    },
  };
}

/** GET /api/ai/settings with the default: Demo, no Gemini key (M7-A). */
export const AI_DEMO: AiSettings = {
  brain: "demo",
  providers: [
    { id: "demo", label: "Demo", enabled: true, tested: true, configured: true },
    { id: "gemini", label: "Gemini (free tier — Google may use this data)", enabled: true, tested: false, configured: false },
    { id: "anthropic", label: "Claude API", enabled: false, tested: false, configured: false },
    { id: "ollama", label: "Local model (Ollama)", enabled: false, tested: false, configured: false },
  ],
  gemini: { key_set: false, key_last4: null, model: "gemini-3.8-flash", badge: "Gemini (free tier — Google may use this data)" },
};
