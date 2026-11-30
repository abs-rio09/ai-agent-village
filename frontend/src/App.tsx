import { lazy } from "react";
import { Link, Navigate, Route, Routes } from "react-router";

import AppShell from "./components/AppShell";
import { UpdateToast } from "./components/pwa";
import { Button, FullScreenMessage } from "./components/ui";
import { ALL_PAGES, isBuilt } from "./nav";
import ChatPage from "./pages/Chat";
import Login from "./pages/Login";
import SetupWizard from "./pages/SetupWizard";
import { useSession } from "./session";

// Code-split routes (no new dependency): Chat (the home page), Login and the setup wizard load
// at once; every other page is its own chunk, fetched the first time it is opened. The
// <Suspense> boundary is in AppShell, around the <Outlet>.
const AgentProfile = lazy(() => import("./pages/AgentProfile"));
const Agents = lazy(() => import("./pages/Agents"));
const AgentWizard = lazy(() => import("./pages/AgentWizard"));
const Approvals = lazy(() => import("./pages/Approvals"));
const AuditLog = lazy(() => import("./pages/AuditLog"));
const ComingSoon = lazy(() => import("./pages/ComingSoon"));
const DocumentsPage = lazy(() => import("./pages/Documents"));
const MemoryPage = lazy(() => import("./pages/Memory"));
const Overview = lazy(() => import("./pages/Overview"));
const Schedules = lazy(() => import("./pages/Schedules"));
const SettingsPage = lazy(() => import("./pages/Settings"));
const Tasks = lazy(() => import("./pages/Tasks"));
const Unions = lazy(() => import("./pages/Unions"));
const Upazilas = lazy(() => import("./pages/Upazilas"));
const VillageMap = lazy(() => import("./pages/VillageMap"));
const Wards = lazy(() => import("./pages/Wards"));

function NotFound() {
  return (
    <section className="panel mx-auto mt-6 max-w-xl px-8 py-12 text-center">
      <p className="eyebrow">404</p>
      <h1 className="mt-2 text-2xl font-semibold text-mist-50">This path leads nowhere</h1>
      <Link to="/" className="mt-6 inline-block text-sm font-medium text-lantern-300 underline-offset-4 hover:underline">
        Back to Chat
      </Link>
    </section>
  );
}

/**
 * Routing rule: setup not done → /setup; not logged in → /login; otherwise the app shell.
 */
export default function App() {
  const { state, refresh } = useSession();

  if (state.phase === "loading") {
    return <FullScreenMessage title="Opening the village gates…" />;
  }
  if (state.phase === "error") {
    return (
      <FullScreenMessage title="Cannot load the Village">
        <p role="alert" className="text-sm text-clay-300">
          {state.message}
        </p>
        <Button onClick={() => void refresh()}>Try again</Button>
      </FullScreenMessage>
    );
  }

  const needsSetup = state.phase === "needs-setup";
  const authed = state.phase === "authed" ? state : null;
  const gate = needsSetup ? "/setup" : "/login";

  return (
    <>
      <UpdateToast />
      <Routes>
      <Route path="/setup" element={needsSetup ? <SetupWizard onComplete={refresh} /> : <Navigate to="/" replace />} />
      <Route
        path="/login"
        element={needsSetup ? <Navigate to="/setup" replace /> : authed ? <Navigate to="/" replace /> : <Login onLoggedIn={refresh} />}
      />
      <Route element={authed ? <AppShell user={authed.user} village={authed.village} /> : <Navigate to={gate} replace />}>
        <Route index element={<ChatPage />} />
        <Route path="/overview" element={authed ? <Overview village={authed.village} /> : null} />
        {/* the old "Agent Chat" placeholder: the Chat home replaces it */}
        <Route path="/chat" element={<Navigate to="/" replace />} />
        <Route path="/map" element={<VillageMap />} />
        <Route path="/upazilas" element={<Upazilas />} />
        <Route path="/unions" element={<Unions />} />
        <Route path="/wards" element={<Wards />} />
        <Route path="/agents" element={<Agents />} />
        <Route path="/agents/new" element={<AgentWizard />} />
        <Route path="/agents/profile" element={<AgentProfile timezone={authed?.village.timezone} />} />
        <Route path="/tasks" element={<Tasks timezone={authed?.village.timezone} />} />
        <Route path="/approvals" element={<Approvals timezone={authed?.village.timezone} />} />
        <Route path="/audit" element={<AuditLog timezone={authed?.village.timezone} />} />
        <Route path="/schedules" element={<Schedules timezone={authed?.village.timezone} />} />
        <Route path="/memory" element={<MemoryPage timezone={authed?.village.timezone} />} />
        <Route path="/documents" element={<DocumentsPage timezone={authed?.village.timezone} />} />
        <Route path="/settings" element={<SettingsPage timezone={authed?.village.timezone} />} />
        {ALL_PAGES.filter((page) => !isBuilt(page)).map((page) => (
          <Route key={page.id} path={page.path} element={<ComingSoon page={page} />} />
        ))}
        <Route path="*" element={<NotFound />} />
      </Route>
      </Routes>
    </>
  );
}
