import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { Thumbs } from "../components/Thumbs";
import { mockFetch } from "./helpers";

describe("👍/👎 (DEV-M9-C)", () => {
  it("rates an answer, switches the rating, and clicking it again takes it back", async () => {
    let current: number | null = null;
    const { callsTo } = mockFetch({
      "PUT /api/feedback": (init) => {
        const body = JSON.parse(String(init?.body)) as { rating: number };
        current = body.rating === 0 ? null : body.rating;
        return { body: { target: "chat_message", target_id: 5, rating: current } };
      },
    });
    render(
      <MemoryRouter>
        <Thumbs target="chat_message" targetId={5} initial={null} />
      </MemoryRouter>,
    );
    const user = userEvent.setup();
    const good = screen.getByRole("button", { name: "Good answer" });
    const bad = screen.getByRole("button", { name: "Bad answer" });
    await user.click(good);
    await waitFor(() => expect(good).toHaveAttribute("aria-pressed", "true"));
    await user.click(bad);
    await waitFor(() => expect(bad).toHaveAttribute("aria-pressed", "true"));
    expect(good).toHaveAttribute("aria-pressed", "false");
    await user.click(bad);
    await waitFor(() => expect(bad).toHaveAttribute("aria-pressed", "false"));
    expect(callsTo("PUT /api/feedback").map((call) => (call.json as { rating: number }).rating)).toEqual([1, -1, 0]);
  });

  it("a task result loads its stored rating", async () => {
    mockFetch({ "GET /api/feedback/task/9": { body: { target: "task", target_id: 9, rating: -1 } } });
    render(
      <MemoryRouter>
        <Thumbs target="task" targetId={9} load />
      </MemoryRouter>,
    );
    const box = screen.getByTestId("thumbs-task-9");
    await waitFor(() => expect(within(box).getByRole("button", { name: "Bad answer" })).toHaveAttribute("aria-pressed", "true"));
  });
});
