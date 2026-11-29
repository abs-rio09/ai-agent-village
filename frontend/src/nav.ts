// The sidebar (docs/ASSISTANT.md §3, D-V2-01): Chat is the home page; the pages built in M1–M5
// are grouped under "Control Room"; everything else (finer admin pages, the Audit Log, Documents
// and the pages that are not built yet) sits under "More".
//
// `milestone` is the milestone in which a page gets built, in the v2 order (D-V2-01): M6 Chat,
// M7 AI Brain, M8 Voice, M9 Suggestions, M10 Documents, M11 Commerce, M12 Operations,
// M13 Messenger. Pages up to BUILT_MILESTONE exist today; every other page renders an honest
// "Coming in M<n>" placeholder with no data.
// The old "Agent Chat" page is gone: the Chat home talks to agents with @mentions (M6 Chat C).
// Communication History has no v2 milestone yet; it stays on M9 — an ASSUMPTION, see PROGRESS.md
// "Needs owner decision".

import {
  Activity,
  Bot,
  Brain,
  Building2,
  CalendarClock,
  ChartColumn,
  Cpu,
  DatabaseBackup,
  FileText,
  House,
  IdCard,
  LayoutDashboard,
  ListChecks,
  Map as MapIcon,
  MessagesSquare,
  Network,
  Package,
  Plug,
  Radio,
  ScrollText,
  Settings,
  ShieldCheck,
  ShoppingCart,
  Store,
  type LucideIcon,
} from "lucide-react";

export interface PageDef {
  id: string;
  path: string;
  label: string;
  icon: LucideIcon;
  milestone: number;
  /** What the page will do once built (from the spec). */
  blurb: string;
  /** True when a first part of the page was built before its milestone. */
  builtEarly?: boolean;
}

export interface NavGroup {
  label: string;
  pages: PageDef[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Assistant",
    pages: [
      { id: "chat", path: "/", label: "Chat", icon: MessagesSquare, milestone: 6, blurb: "Ask the Village Assistant, give work, follow tasks and approvals." },
    ],
  },
  {
    label: "Control Room",
    pages: [
      { id: "overview", path: "/overview", label: "Overview", icon: LayoutDashboard, milestone: 1, blurb: "Your village at a glance." },
      { id: "map", path: "/map", label: "Map", icon: MapIcon, milestone: 5, blurb: "A clickable map of the village: Upazila buildings, Union offices, Wards and the agents working in them." },
      { id: "upazilas", path: "/upazilas", label: "Organization", icon: Building2, milestone: 2, blurb: "Create and manage Upazilas, and generate a standard structure from a template." },
      { id: "agents", path: "/agents", label: "Agents", icon: Bot, milestone: 3, blurb: "Create agents from templates, assign them to offices, and enable, pause or disable them." },
      { id: "tasks", path: "/tasks", label: "Tasks", icon: ListChecks, milestone: 3, blurb: "Send requests to the Central Manager and follow how they are delegated." },
      { id: "approvals", path: "/approvals", label: "Approvals", icon: ShieldCheck, milestone: 4, blurb: "Approve or reject sensitive actions that agents request." },
      // Built early by M4: the three memory scopes. Knowledge search over documents is M10.
      { id: "memory", path: "/memory", label: "Memory", icon: Brain, milestone: 10, builtEarly: true, blurb: "Review and delete Village, Upazila and Agent memories." },
      { id: "schedules", path: "/schedules", label: "Schedules", icon: CalendarClock, milestone: 4, blurb: "Tasks that are created by themselves: at an interval or at a time of day." },
      // Built early by DEV-APP-01: only "Devices & sessions". The rest of the page is M12.
      { id: "settings", path: "/settings", label: "Settings", icon: Settings, milestone: 12, builtEarly: true, blurb: "The chat's AI brain (Demo / Gemini), devices, and later village name, timezone and password." },
    ],
  },
  {
    label: "More",
    pages: [
      { id: "unions", path: "/unions", label: "Union Management", icon: Network, milestone: 2, blurb: "Manage the Unions inside each Upazila." },
      { id: "wards", path: "/wards", label: "Ward & Office Management", icon: House, milestone: 2, blurb: "Manage Wards and the Office that belongs to each one." },
      { id: "agent-profile", path: "/agents/profile", label: "Agent Profile", icon: IdCard, milestone: 3, blurb: "One agent's role, instructions, tools, permissions and task history." },
      { id: "audit", path: "/audit", label: "Audit Log", icon: ScrollText, milestone: 4, blurb: "Who did what and when: tool use, approvals, agent changes and logins." },
      // Built early (DEV-M6-A, now M10 Part A): upload, list, download, delete (with approval).
      { id: "documents", path: "/documents", label: "Documents", icon: FileText, milestone: 10, builtEarly: true, blurb: "Upload, organise and search local documents." },
      { id: "communication", path: "/communication", label: "Communication History", icon: Radio, milestone: 9, blurb: "The structured messages agents send to each other." },
      { id: "ai-models", path: "/ai-models", label: "AI Model Settings", icon: Cpu, milestone: 7, blurb: "Per-agent AI models and more providers (Ollama, Claude API). Choosing Demo or Gemini for chat is already in Settings → AI brain." },
      { id: "commerce", path: "/commerce", label: "Commerce Dashboard", icon: Store, milestone: 11, blurb: "Sales, orders and stock at a glance." },
      { id: "products", path: "/products", label: "Product & Inventory Management", icon: Package, milestone: 11, blurb: "Products, variants, prices and stock history." },
      { id: "orders", path: "/orders", label: "Order Management", icon: ShoppingCart, milestone: 11, blurb: "Orders, deliveries and payment records." },
      { id: "reports", path: "/reports", label: "Reports & Analytics", icon: ChartColumn, milestone: 12, blurb: "Generated reports and activity analytics." },
      { id: "backup", path: "/backup", label: "Backup & Restore", icon: DatabaseBackup, milestone: 12, blurb: "Create and restore backups of the village." },
      { id: "health", path: "/health", label: "System Health & Logs", icon: Activity, milestone: 12, blurb: "Server health, background jobs and logs." },
      { id: "integrations", path: "/integrations", label: "Integration Settings", icon: Plug, milestone: 13, blurb: "Connector configuration and status (for example Messenger)." },
    ],
  },
];

export const ALL_PAGES: PageDef[] = NAV_GROUPS.flatMap((group) => group.pages);

/** The last milestone whose pages are really built. */
export const BUILT_MILESTONE = 6;

export function isBuilt(page: PageDef): boolean {
  return page.milestone <= BUILT_MILESTONE || page.builtEarly === true;
}

export function findPage(pathname: string): PageDef | undefined {
  return ALL_PAGES.find((page) => page.path === pathname);
}
