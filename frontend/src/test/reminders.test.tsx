import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { FiredReminder } from "../api";
import { ReminderAlerts } from "../components/ReminderAlerts";
import { MockEventSource, mockFetch } from "./helpers";

const LIST = "GET /api/tasks/reminders";
const FIRED: FiredReminder = { id: 9, title: "remind me to call Rahim tomorrow at 9am", due_at: "2026-12-02T03:00:00Z", reminded_at: "2026-12-02T03:00:20Z" };

class FakeNotification {
  static permission: NotificationPermission = "granted";
  static shown: { title: string; options?: NotificationOptions }[] = [];
  static requestPermission = vi.fn(async () => "granted" as NotificationPermission);
  constructor(title: string, options?: NotificationOptions) {
    FakeNotification.shown.push({ title, options });
  }
}

beforeEach(() => {
  localStorage.clear();
  FakeNotification.shown = [];
  FakeNotification.permission = "granted";
  FakeNotification.requestPermission.mockClear();
  vi.stubGlobal("Notification", FakeNotification);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("Reminder alerts (DEV-TASK-02)", () => {
  it("shows a fired reminder once, with a browser notification, and Done closes the task", async () => {
    const routes: Parameters<typeof mockFetch>[0] = {
      [LIST]: { body: [FIRED] },
      "POST /api/tasks/9/done": () => {
        routes[LIST] = { body: [] };
        return { body: {} };
      },
    };
    const { callsTo } = mockFetch(routes);
    const user = userEvent.setup();
    render(<ReminderAlerts timezone="Asia/Dhaka" />);

    const toast = await screen.findByRole("alert", { name: "Reminder 9" });
    expect(toast).toHaveTextContent("Reminder: remind me to call Rahim tomorrow at 9am");
    expect(FakeNotification.shown).toEqual([{ title: "⏰ Reminder", options: { body: FIRED.title, tag: "village-reminder-9@2026-12-02T03:00:20Z" } }]);

    await user.click(screen.getByRole("button", { name: "Done" }));
    await waitFor(() => expect(screen.queryByRole("alert", { name: "Reminder 9" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/9/done")).toHaveLength(1);
  });

  it("does not show the same firing again after a reload, but shows it again after a snooze", async () => {
    const routes: Parameters<typeof mockFetch>[0] = { [LIST]: { body: [FIRED] } };
    mockFetch(routes);
    const first = render(<ReminderAlerts />);
    await screen.findByRole("alert", { name: "Reminder 9" });
    first.unmount();

    render(<ReminderAlerts />); // a reload: same firing → no toast, no second notification
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 30));
    });
    expect(screen.queryByRole("alert", { name: "Reminder 9" })).not.toBeInTheDocument();
    expect(FakeNotification.shown).toHaveLength(1);

    routes[LIST] = { body: [{ ...FIRED, reminded_at: "2026-12-02T03:10:30Z" }] }; // snoozed, fired again
    act(() => MockEventSource.hint("tasks"));
    expect(await screen.findByRole("alert", { name: "Reminder 9" })).toBeInTheDocument();
    expect(FakeNotification.shown).toHaveLength(2);
  });

  it("snoozes for 10 minutes", async () => {
    const routes: Parameters<typeof mockFetch>[0] = { [LIST]: { body: [FIRED] }, "POST /api/tasks/9/snooze": { body: {} } };
    const { callsTo } = mockFetch(routes);
    const user = userEvent.setup();
    render(<ReminderAlerts />);
    await user.click(await screen.findByRole("button", { name: "Snooze 10 min" }));
    await waitFor(() => expect(screen.queryByRole("alert", { name: "Reminder 9" })).not.toBeInTheDocument());
    expect(callsTo("POST /api/tasks/9/snooze")[0]?.json).toEqual({ minutes: 10 });
  });

  it("asks for notification permission only once, and only when the owner clicks", async () => {
    FakeNotification.permission = "default";
    mockFetch({ [LIST]: { body: [FIRED] } });
    const user = userEvent.setup();
    render(<ReminderAlerts />);
    await screen.findByRole("alert", { name: "Reminder 9" });
    expect(FakeNotification.requestPermission).not.toHaveBeenCalled();
    expect(FakeNotification.shown).toHaveLength(0); // not allowed: no notification, the toast only
    await user.click(screen.getByRole("button", { name: "Desktop alerts" }));
    expect(FakeNotification.requestPermission).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("button", { name: "Desktop alerts" })).not.toBeInTheDocument();
    expect(localStorage.getItem("village.notifications.asked")).toBe("1");
  });

  it("shows nothing when no reminder fired", async () => {
    const { callsTo } = mockFetch({ [LIST]: { body: [] } });
    const { container } = render(<ReminderAlerts />);
    await waitFor(() => expect(callsTo(LIST)).toHaveLength(1));
    expect(container).toBeEmptyDOMElement();
  });
});
