import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";

import Markdown, { parseBlocks, safeHref } from "../components/Markdown";

function show(text: string) {
  const { container } = render(
    <MemoryRouter>
      <Markdown text={text} />
    </MemoryRouter>,
  );
  return container;
}

describe("in-house Markdown", () => {
  it("keeps a script tag and other HTML as plain text", () => {
    const container = show('<script>alert("x")</script> and <img src=x onerror=alert(1)> **<b>bold</b>**');
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector("b")).toBeNull();
    expect(container).toHaveTextContent('<script>alert("x")</script> and <img src=x onerror=alert(1)> <b>bold</b>');
    expect(container.querySelector("strong")).toHaveTextContent("<b>bold</b>");
  });

  it("never links javascript:, data: or protocol-relative targets", () => {
    const container = show("[a](javascript:alert(1)) [b](data:text/html,x) [c](//evil.example) [d](JAVASCRIPT:alert(1))");
    expect(container.querySelector("a")).toBeNull();
    expect(container).toHaveTextContent("[a](javascript:alert(1))");
    expect(safeHref("vbscript:x")).toBeNull();
    expect(safeHref("https://example.org/x")).toEqual({ href: "https://example.org/x", internal: false });
    expect(safeHref("/tasks?id=3")).toEqual({ href: "/tasks?id=3", internal: true });
  });

  it("renders paragraphs, bold, italic, inline code, lists, headings and links", () => {
    const container = show(
      [
        "## Plan",
        "First **bold** and *italic* and _also italic_ and `code_here` line",
        "second line",
        "",
        "- one",
        "- two with [docs](https://example.org)",
        "",
        "1. first",
        "2. [Tasks](/tasks)",
        "",
        "snake_case_stays and 2 * 3 = 6 stays",
      ].join("\n"),
    );
    expect(screen.getByRole("heading", { name: "Plan" })).toBeInTheDocument();
    expect(container.querySelector("strong")).toHaveTextContent("bold");
    expect([...container.querySelectorAll("em")].map((node) => node.textContent)).toEqual(["italic", "also italic"]);
    expect(container.querySelector("code")).toHaveTextContent("code_here");
    expect(container.querySelector("p br")).not.toBeNull(); // a single line break is kept
    const [bullets, numbers] = screen.getAllByRole("list");
    expect(within(bullets!).getAllByRole("listitem").map((item) => item.textContent)).toEqual(["one", "two with docs"]);
    expect(numbers!.tagName).toBe("OL");
    const external = screen.getByRole("link", { name: "docs" });
    expect(external).toHaveAttribute("href", "https://example.org");
    expect(external).toHaveAttribute("rel", "noopener noreferrer");
    expect(external).toHaveAttribute("target", "_blank");
    expect(screen.getByRole("link", { name: "Tasks" })).toHaveAttribute("href", "/tasks");
    expect(screen.getByRole("link", { name: "Tasks" })).not.toHaveAttribute("target");
    expect(container).toHaveTextContent("snake_case_stays and 2 * 3 = 6 stays");
  });

  it("shows Bangla text unchanged, also inside formatting", () => {
    const container = show("আমার **পরীক্ষা** শুক্রবার\n- বাংলা _লেখা_");
    expect(container).toHaveTextContent("আমার পরীক্ষা শুক্রবার");
    expect(container.querySelector("strong")).toHaveTextContent("পরীক্ষা");
    expect(container.querySelector("em")).toHaveTextContent("লেখা");
  });

  it("shows fenced code as code, keeps markup inside it literal, and copies it", async () => {
    const user = userEvent.setup(); // (user-event puts its own clipboard in place: ours goes after it)
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    const code = 'const a = "**not bold**";\n<script>x</script>';
    const container = show("Before\n```ts\n" + code + "\n```\nAfter");
    const pre = container.querySelector("pre")!;
    expect(pre).toHaveTextContent('const a = "**not bold**";');
    expect(pre.querySelector("strong")).toBeNull();
    expect(container.querySelector("script")).toBeNull();
    expect(screen.getByText("ts")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Copy" }));
    expect(writeText).toHaveBeenCalledWith(code);
    expect(await screen.findByRole("button", { name: "Copied" })).toBeInTheDocument();
  });

  it("says so when copying is not possible", async () => {
    const user = userEvent.setup();
    Object.defineProperty(navigator, "clipboard", { value: { writeText: vi.fn().mockRejectedValue(new Error("denied")) }, configurable: true });
    show("```\nx\n```");
    await user.click(screen.getByRole("button", { name: "Copy" }));
    expect(await screen.findByRole("button", { name: "Copy failed" })).toBeInTheDocument();
  });

  it("shows an unclosed fence (an answer still streaming) as code so far", () => {
    expect(parseBlocks("Here:\n```py\nprint(1)")).toEqual([
      { kind: "p", lines: ["Here:"] },
      { kind: "code", lang: "py", code: "print(1)" },
    ]);
  });
});
