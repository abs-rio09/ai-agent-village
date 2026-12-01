import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import type { TaskDetail } from "../api";
import { ChatTaskCard } from "../components/ChatTaskCard";
import { makeTask, mockFetch } from "./helpers";

function held(extra: Partial<TaskDetail> = {}): TaskDetail {
  return { ...makeTask({ id: 4, title: "remind me to stretch in 1 minute", kind: "reminder", status: "ASSIGNED" }), children: [], messages: [], ...extra };
}

function renderCard() {
  render(
    <MemoryRouter>
      <ChatTaskCard taskId={4} />
    </MemoryRouter>,
  );
  return userEvent.setup();
}

describe("Chat task card — reminders (DEV-TASK-02)", () => {
  it("a fired reminder has Done and Snooze 10 min, and shows its due time", async () => {
    const routes: Parameters<typeof mockFetch>[0] = {
      "GET /api/tasks/4": { body: held({ due_at: "2026-12-01T03:00:00Z", reminded_at: "2026-12-01T03:00:30Z" }) },
      "POST /api/tasks/4/snooze": () => {
        routes["GET /api/tasks/4"] = { body: held({ due_at: "2026-12-01T03:10:30Z", reminded_at: null }) };
        return { body: {} };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderCard();
    expect(await screen.findByTestId("chat-task-due")).toHaveTextContent("Due:");
    await user.click(screen.getByRole("button", { name: "Snooze 10 min" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Snooze 10 min" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/4/snooze")[0]?.json).toEqual({ minutes: 10 });
    expect(screen.getByRole("button", { name: "Done" })).toBeInTheDocument(); // still open
  });

  it("Done marks the reminder done; then no buttons are left", async () => {
    const routes: Parameters<typeof mockFetch>[0] = {
      "GET /api/tasks/4": { body: held() },
      "POST /api/tasks/4/done": () => {
        routes["GET /api/tasks/4"] = { body: held({ status: "SUCCEEDED" }) };
        return { body: {} };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderCard();
    expect(screen.queryByRole("button", { name: "Snooze 10 min" })).not.toBeInTheDocument(); // not fired yet
    await user.click(await screen.findByRole("button", { name: "Done" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Done" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/4/done")).toHaveLength(1);
  });

  it("an agent's task gets no Done button, but can be cancelled (DEV-UX-01)", async () => {
    const running = { ...held(), kind: "request", status: "RUNNING" as const };
    const routes: Parameters<typeof mockFetch>[0] = {
      "GET /api/tasks/4": { body: running },
      "POST /api/tasks/4/cancel": () => {
        routes["GET /api/tasks/4"] = { body: { ...running, status: "CANCELLED" } };
        return { body: {} };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = renderCard();
    await screen.findByText("remind me to stretch in 1 minute");
    expect(screen.queryByRole("button", { name: "Done" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Cancel" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/4/cancel")).toHaveLength(1);
  });

  it("a finished task has no buttons", async () => {
    mockFetch({ "GET /api/tasks/4": { body: { ...held(), status: "SUCCEEDED" } } });
    renderCard();
    await screen.findByText("remind me to stretch in 1 minute");
    expect(screen.queryAllByRole("button")).toHaveLength(0);
  });
});

describe("Chat task card — agent result (DEV-WORK-01)", () => {
  it("shows the delegated agent's result as Markdown, folded when long", async () => {
    const mina = { id: 7, display_name: "Mina", role: "Study Assistant", is_central_manager: false } as TaskDetail["assigned_agent"];
    const child = makeTask({ id: 5, kind: "delegated", status: "SUCCEEDED", assigned_agent: mina, output: `## Week plan\n\n- Mon: maths\n\n${"x ".repeat(400)}\n\n---\n**DONE** — Mina wrote it.` });
    const parent = { ...held(), kind: "request", status: "SUCCEEDED" as const, output: "Central Manager report", children: [child] };
    mockFetch({ "GET /api/tasks/4": { body: parent } });
    const user = renderCard();
    const result = await screen.findByTestId("task-result");
    expect(result).toHaveTextContent("Result from Mina");
    expect(screen.getByRole("heading", { name: "Week plan" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Show all" }));
    expect(screen.getByRole("button", { name: "Show less" })).toBeInTheDocument();
  });

  it("a held reminder shows no result block", async () => {
    mockFetch({ "GET /api/tasks/4": { body: held({ status: "SUCCEEDED", output: "Personal reminder, kept by the Central Manager" }) } });
    renderCard();
    await screen.findByTestId("chat-task-card");
    await waitFor(() => expect(screen.queryByText(/Loading task/)).not.toBeInTheDocument());
    expect(screen.queryByTestId("task-result")).not.toBeInTheDocument();
  });
});
