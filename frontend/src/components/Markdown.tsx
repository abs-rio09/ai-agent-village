// A small in-house Markdown renderer for chat messages (no dependency, M6 Chat).
//
// Safe by construction: it never builds HTML strings and never uses dangerouslySetInnerHTML.
// Every piece of text becomes a React text node, which React escapes, so "<script>" in a message
// is shown as the characters "<script>". Links are only made for http(s):, mailto: and paths
// inside the app ("/tasks"); anything else (javascript:, data:, …) stays plain text.
//
// Supported: paragraphs (single line breaks kept), # / ## / ### headings, **bold** / __bold__,
// *italic* / _italic_, `inline code`, ``` fenced code ``` with a Copy button, "- " / "* " lists,
// "1. " lists and [text](url) links. An unclosed fence (an answer still streaming) is shown as
// code so far.

import { Check, Copy } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router";

type Block =
  | { kind: "p"; lines: string[] }
  | { kind: "h"; level: 1 | 2 | 3; text: string }
  | { kind: "ul" | "ol"; items: string[] }
  | { kind: "code"; lang: string; code: string };

const FENCE = /^\s*```\s*([\w+-]*)\s*$/;
const HEADING = /^(#{1,3})\s+(.*)$/;
const BULLET = /^\s*[-*+]\s+(.*)$/;
const NUMBERED = /^\s*\d{1,3}[.)]\s+(.*)$/;

export function parseBlocks(source: string): Block[] {
  const lines = source.replace(/\r\n?/g, "\n").split("\n");
  const blocks: Block[] = [];
  let paragraph: string[] = [];
  const flush = () => {
    if (paragraph.length) blocks.push({ kind: "p", lines: paragraph });
    paragraph = [];
  };
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]!;
    const fence = FENCE.exec(line);
    if (fence) {
      flush();
      const code: string[] = [];
      i++;
      while (i < lines.length && !FENCE.test(lines[i]!)) code.push(lines[i++]!);
      blocks.push({ kind: "code", lang: fence[1] ?? "", code: code.join("\n") });
      continue;
    }
    if (!line.trim()) {
      flush();
      continue;
    }
    const heading = HEADING.exec(line);
    if (heading) {
      flush();
      blocks.push({ kind: "h", level: heading[1]!.length as 1 | 2 | 3, text: heading[2]! });
      continue;
    }
    const bullet = BULLET.exec(line);
    const numbered = bullet ? null : NUMBERED.exec(line);
    if (bullet || numbered) {
      flush();
      const kind = bullet ? "ul" : "ol";
      const last = blocks.at(-1);
      const text = (bullet ?? numbered)![1]!;
      if (last && last.kind === kind) last.items.push(text);
      else blocks.push({ kind, items: [text] });
      continue;
    }
    // a line right after a list item with no marker continues a paragraph of its own
    paragraph.push(line);
  }
  flush();
  return blocks;
}

/** A link target we are willing to follow; null for anything else. */
export function safeHref(raw: string): { href: string; internal: boolean } | null {
  const href = raw.trim();
  if (/^https?:\/\/[^\s]+$/i.test(href) || /^mailto:[^\s]+$/i.test(href)) return { href, internal: false };
  if (/^\/(?!\/)[^\s]*$/.test(href)) return { href, internal: true };
  return null;
}

// Inline patterns, tried at every position; the earliest match wins.
const INLINE: Array<{ kind: "code" | "link" | "bold" | "italic"; re: RegExp }> = [
  { kind: "code", re: /`([^`\n]+)`/ },
  { kind: "link", re: /\[([^\]\n]+)\]\(([^)\s]+)\)/ },
  { kind: "bold", re: /\*\*(?=\S)([^*]+?)\*\*|__(?=\S)([^_]+?)__/ },
  { kind: "italic", re: /\*(?=\S)([^*\n]+?)\*|(?<![\p{L}\p{N}_])_(?=\S)([^_\n]+?)_(?![\p{L}\p{N}_])/u },
];

export function renderInline(text: string, keyPrefix = "i"): ReactNode[] {
  const out: ReactNode[] = [];
  let rest = text;
  let n = 0;
  while (rest) {
    let best: { kind: (typeof INLINE)[number]["kind"]; match: RegExpExecArray } | null = null;
    for (const { kind, re } of INLINE) {
      const match = re.exec(rest);
      if (match && (best === null || match.index < best.match.index)) best = { kind, match };
    }
    if (!best) {
      out.push(rest);
      break;
    }
    const { kind, match } = best;
    if (match.index > 0) out.push(rest.slice(0, match.index));
    const key = `${keyPrefix}-${n++}`;
    const inner = match[1] ?? match[2] ?? "";
    if (kind === "code") {
      out.push(
        <code key={key} className="rounded bg-night-800 px-1 py-0.5 font-mono text-[0.85em] text-lantern-200">
          {inner}
        </code>,
      );
    } else if (kind === "link") {
      const target = safeHref(match[2]!);
      const label = renderInline(match[1]!, key);
      if (!target) out.push(match[0]);
      else if (target.internal)
        out.push(
          <Link key={key} to={target.href} className="text-river-300 underline underline-offset-2 hover:text-river-400">
            {label}
          </Link>,
        );
      else
        out.push(
          <a key={key} href={target.href} target="_blank" rel="noopener noreferrer" className="text-river-300 underline underline-offset-2 hover:text-river-400">
            {label}
          </a>,
        );
    } else if (kind === "bold") {
      out.push(
        <strong key={key} className="font-semibold text-mist-50">
          {renderInline(inner, key)}
        </strong>,
      );
    } else {
      out.push(<em key={key}>{renderInline(inner, key)}</em>);
    }
    rest = rest.slice(match.index + match[0].length);
  }
  return out;
}

function CodeBlock({ code, lang }: { code: string; lang: string }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  async function copy() {
    try {
      if (!navigator.clipboard) throw new Error("no clipboard");
      await navigator.clipboard.writeText(code);
      setState("copied");
    } catch {
      setState("failed");
    }
    window.setTimeout(() => setState("idle"), 2000);
  }
  return (
    <div className="my-2 overflow-hidden rounded-lg border border-night-600 bg-night-950">
      <div className="flex items-center justify-between border-b border-night-700 px-3 py-1">
        <span className="font-mono text-[11px] text-mist-500">{lang || "code"}</span>
        <button
          type="button"
          onClick={() => void copy()}
          className="inline-flex min-h-8 items-center gap-1 rounded px-2 text-[11px] text-mist-300 hover:bg-night-800 hover:text-mist-50"
        >
          {state === "copied" ? <Check size={12} aria-hidden="true" /> : <Copy size={12} aria-hidden="true" />}
          {state === "copied" ? "Copied" : state === "failed" ? "Copy failed" : "Copy"}
        </button>
      </div>
      <pre className="thin-scroll overflow-x-auto p-3 font-mono text-[13px] leading-relaxed text-mist-100">
        <code>{code}</code>
      </pre>
    </div>
  );
}

export default function Markdown({ text }: { text: string }) {
  const blocks = parseBlocks(text);
  return (
    <div className="space-y-2 break-words leading-relaxed">
      {blocks.map((block, index) => {
        const key = `b${index}`;
        switch (block.kind) {
          case "code":
            return <CodeBlock key={key} code={block.code} lang={block.lang} />;
          case "h": {
            const Tag = (`h${block.level + 2}` as "h3" | "h4" | "h5");
            return (
              <Tag key={key} className="font-semibold text-mist-50">
                {renderInline(block.text, key)}
              </Tag>
            );
          }
          case "ul":
          case "ol": {
            const Tag = block.kind;
            return (
              <Tag key={key} className={block.kind === "ul" ? "list-disc space-y-0.5 pl-5" : "list-decimal space-y-0.5 pl-5"}>
                {block.items.map((item, itemIndex) => (
                  <li key={`${key}-${itemIndex}`}>{renderInline(item, `${key}-${itemIndex}`)}</li>
                ))}
              </Tag>
            );
          }
          default:
            return (
              <p key={key}>
                {block.lines.map((line, lineIndex) => (
                  <span key={`${key}-${lineIndex}`}>
                    {lineIndex > 0 && <br />}
                    {renderInline(line, `${key}-${lineIndex}`)}
                  </span>
                ))}
              </p>
            );
        }
      })}
    </div>
  );
}
