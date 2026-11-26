// The 22 dashboard pages from docs/SPEC.md §13, grouped for the sidebar, plus two pages M4 added:
// the Audit Log (SPEC §15) and Schedules (SPEC §9), which the SPEC asks for but does not list.
//
// `milestone` is the milestone in which a page gets built. Pages up to BUILT_MILESTONE exist
// today; every other page renders an honest "Coming in M<n>" placeholder with no data.
// NOTE: the M5-M9 assignment below is provisional — adjust it here if the build plan differs.
// M3 built Agent Management, Agent Profile and the Task Center. AI Model Settings is M9 (owner's
// decision, DEV-M4). M4 built the Approval Center and the Audit Log; M5 the Village Map. Agent Chat and Communication
// History were not part of M3 or M4; they are parked on M9 — an ASSUMPTION, change it here.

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
    label: "Village",
    pages: [
      { id: "overview", path: "/", label: "Village Overview", icon: LayoutDashboard, milestone: 1, blurb: "Your village at a glance." },
      { id: "map", path: "/map", label: "Interactive Village Map", icon: MapIcon, milestone: 5, blurb: "A clickable map of the village: Upazila buildings, Union offices, Wards and the agents working in them." },
    ],
  },
  {
    label: "Administration",
    pages: [
      { id: "upazilas", path: "/upazilas", label: "Upazila Management", icon: Building2, milestone: 2, blurb: "Create and manage Upazilas, and generate a standard structure from a template." },
      { id: "unions", path: "/unions", label: "Union Management", icon: Network, milestone: 2, blurb: "Manage the Unions inside each Upazila." },
      { id: "wards", path: "/wards", label: "Ward & Office Management", icon: House, milestone: 2, blurb: "Manage Wards and the Office that belongs to each one." },
    ],
  },
  {
    label: "Agents",
    pages: [
      { id: "agents", path: "/agents", label: "Agent Management", icon: Bot, milestone: 3, blurb: "Create agents from templates, assign them to offices, and enable, pause or disable them." },
      { id: "agent-profile", path: "/agents/profile", label: "Agent Profile", icon: IdCard, milestone: 3, blurb: "One agent's role, instructions, tools, permissions and task history." },
      { id: "agent-chat", path: "/chat", label: "Agent Chat", icon: MessagesSquare, milestone: 9, blurb: "Talk to an agent directly." },
    ],
  },
  {
    label: "Operations",
    pages: [
      { id: "tasks", path: "/tasks", label: "Task Center", icon: ListChecks, milestone: 3, blurb: "Send requests to the Central Manager and follow how they are delegated." },
      { id: "approvals", path: "/approvals", label: "Approval Center", icon: ShieldCheck, milestone: 4, blurb: "Approve or reject sensitive actions that agents request." },
      { id: "schedules", path: "/schedules", label: "Schedules", icon: CalendarClock, milestone: 4, blurb: "Tasks that are created by themselves: at an interval or at a time of day." },
      { id: "audit", path: "/audit", label: "Audit Log", icon: ScrollText, milestone: 4, blurb: "Who did what and when: tool use, approvals, agent changes and logins." },
      { id: "communication", path: "/communication", label: "Communication History", icon: Radio, milestone: 9, blurb: "The structured messages agents send to each other." },
    ],
  },
  {
    label: "Knowledge",
    pages: [
      // Built early by M4: the three memory scopes. Knowledge search over documents is still M6.
      { id: "memory", path: "/memory", label: "Memory & Knowledge Center", icon: Brain, milestone: 6, builtEarly: true, blurb: "Review and delete Village, Upazila and Agent memories." },
      // Built early by M6 Part A: upload, list, download, delete (with approval). The full Document
      // Manager (search, notes, summaries, viewer) is M6 Part C.
      { id: "documents", path: "/documents", label: "Documents", icon: FileText, milestone: 6, builtEarly: true, blurb: "Upload, organise and search local documents." },
    ],
  },
  {
    label: "Commerce",
    pages: [
      { id: "commerce", path: "/commerce", label: "Commerce Dashboard", icon: Store, milestone: 7, blurb: "Sales, orders and stock at a glance." },
      { id: "products", path: "/products", label: "Product & Inventory Management", icon: Package, milestone: 7, blurb: "Products, variants, prices and stock history." },
      { id: "orders", path: "/orders", label: "Order Management", icon: ShoppingCart, milestone: 7, blurb: "Orders, deliveries and payment records." },
    ],
  },
  {
    label: "Insights",
    pages: [
      { id: "reports", path: "/reports", label: "Reports & Analytics", icon: ChartColumn, milestone: 8, blurb: "Generated reports and activity analytics." },
    ],
  },
  {
    label: "System",
    pages: [
      { id: "integrations", path: "/integrations", label: "Integration Settings", icon: Plug, milestone: 7, blurb: "Connector configuration and status (for example Messenger)." },
      { id: "ai-models", path: "/ai-models", label: "AI Model Settings", icon: Cpu, milestone: 9, blurb: "Choose and test the AI provider: Demo, Ollama or Anthropic." },
      // Built early by DEV-APP-01: only "Devices & sessions". The rest of the page is still M8.
      { id: "settings", path: "/settings", label: "Application Settings", icon: Settings, milestone: 8, builtEarly: true, blurb: "Village name, timezone, password and other application settings." },
      { id: "backup", path: "/backup", label: "Backup & Restore", icon: DatabaseBackup, milestone: 8, blurb: "Create and restore backups of the village." },
      { id: "health", path: "/health", label: "System Health & Logs", icon: Activity, milestone: 8, blurb: "Server health, background jobs and logs." },
    ],
  },
];

export const ALL_PAGES: PageDef[] = NAV_GROUPS.flatMap((group) => group.pages);

/** The last milestone whose pages are really built. */
export const BUILT_MILESTONE = 5;

export function isBuilt(page: PageDef): boolean {
  return page.milestone <= BUILT_MILESTONE || page.builtEarly === true;
}

export function findPage(pathname: string): PageDef | undefined {
  return ALL_PAGES.find((page) => page.path === pathname);
}
