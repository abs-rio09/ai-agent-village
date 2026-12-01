"""Agents do real work with the local Ollama model (DEV-WORK-01).

When the owner chose Ollama as the village's AI brain (Settings → AI brain), an agent that gets a
task writes its result with the model, from its own role prompt (name, role, place in the village,
the owner's instructions for it). Without Ollama the Demo provider answers as before.

Limits, kept light for 8 GB RAM and no GPU: num_ctx 2048, at most ~700 answer tokens, 120 s per
task (the single task queue waits that long at most). The call is synchronous: it runs on the
task worker's thread, never on the web server's event loop.

The agent has no tools, no files, no internet and no shell: it can only write text. A tool is
only ever ASKED for by the fixed rules the Demo provider uses (for example "send message to
customer" → a SENSITIVE tool → the Chairman's approval); the task runner decides through
app.tools.call_tool, as for every provider.

Every result ends with a report the SYSTEM writes (ASSISTANT.md §5, Strict mode):
  DONE        — the model wrote a result and it is saved as the task's output;
  PARTLY DONE — the model said so, or its answer was cut at the length limit, or it said
                "not done" but still wrote a real result (≥ 200 characters: kept, not thrown away);
  NOT DONE    — the model said it cannot do it and wrote little (the task FAILS with that reason),
                or Ollama failed (the task FAILS with the plain-words reason).
Every "STATUS:" line is taken out of the result, wherever the model put it (DEV-QA-02).
The model's own words never make a task DONE: only a saved, non-empty result does.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Literal

import httpx

from app.ai import ollama
from app.ai.providers import ProviderError
from app.providers.base import AgentContext, TaskContext, ToolRequest

log = logging.getLogger("village.ai")

NUM_PREDICT = 700  # the longest result, in tokens
TIMEOUT_SECONDS = 120.0
# Characters of the request / the owner's instructions that are sent (≈ 3 chars per token; the
# role prompt + request must leave room for the 700-token answer in num_ctx 2048).
REQUEST_CHARS = 2400
INSTRUCTIONS_CHARS = 900
# A "NOT DONE" with at least this much written is kept as PARTLY DONE (the result is not thrown away).
SUBSTANTIAL_CHARS = 200

Outcome = Literal["DONE", "PARTLY DONE", "NOT DONE"]

_STATUS_LINE = re.compile(
    r"^[\s*_#>`-]*status[\s*_]*[:\-–—]\s*[*_]*\s*(partly done|partially done|not done|done)\b[*_]*\s*[:\-–—.,]?\s*(.*)$",
    re.I,
)

WORK_RULES = """How you work:
- Do the task yourself, now, in this answer: write the plan, the draft, the notes, the list or the explanation that was asked for. Use clear Markdown (short headings, lists).
- You have NO tools, NO internet, NO files and NO shell. You cannot send, save, book, buy, pay, schedule or look anything up. Never say that you did; write the text the owner can use instead (for an e-mail: the draft).
- Never invent facts about the owner (names, dates, prices, numbers). Where something is missing, write a clear placeholder like [date] and say what is needed.
- English unless the task is in Bangla or asks for Bangla. Keep it under about 400 words.
- End with exactly one last line, one of:
STATUS: DONE
STATUS: PARTLY DONE: <what is missing and why>
STATUS: NOT DONE: <why you cannot do it and what the owner must give>"""


@dataclass(frozen=True)
class WorkResult:
    text: str  # the result, with the system's report at the end
    outcome: Outcome
    reason: str  # for PARTLY DONE / NOT DONE
    model: str
    seconds: float


def role_prompt(agent: AgentContext) -> str:
    """The system prompt of one agent: who it is, where it works, the owner's rules for it."""
    where = f" in {agent.location}" if agent.location else ""
    lines = [
        f'You are {agent.display_name}, the {agent.role}{where} of "AI Agent Village", a private app on the owner\'s own PC. '
        "The owner (the Chairman) gave you a task.",
    ]
    instructions = " ".join(agent.system_instructions.split())
    if instructions:
        lines.append(f"The owner's instructions for you: {instructions[:INSTRUCTIONS_CHARS]}")
    lines.append(WORK_RULES)
    return "\n\n".join(lines)


def task_message(task: TaskContext) -> str:
    text = task.title.strip()
    if task.description.strip():
        text += "\n\n" + task.description.strip()
    if len(text) > REQUEST_CHARS:
        text = text[: REQUEST_CHARS - 1].rstrip() + "…"
    return f"Task: {text}"


def split_status(text: str) -> tuple[str, Outcome | None, str]:
    """(the result without ANY "STATUS:" line, the combined claim or None, the reasons).

    A small model does not always end with one status line: it may put it first, or write several
    (DEV-QA-02). Every status line is taken out; the claim is the most cautious one (NOT DONE >
    PARTLY DONE > DONE) and the reasons of the not-done ones are joined."""
    kept: list[str] = []
    claims: list[tuple[Outcome, str]] = []
    for line in text.strip().splitlines():
        match = _STATUS_LINE.match(line.strip())
        if match is None:
            kept.append(line)
            continue
        word = match.group(1).lower()
        claim: Outcome = "NOT DONE" if word == "not done" else "PARTLY DONE" if "part" in word else "DONE"
        claims.append((claim, match.group(2).strip(" *_`.")))
    body = "\n".join(kept).strip()
    if not claims:
        return body, None, ""
    found = {claim for claim, _ in claims}
    combined: Outcome = "NOT DONE" if "NOT DONE" in found else "PARTLY DONE" if "PARTLY DONE" in found else "DONE"
    reasons = list(dict.fromkeys(reason for claim, reason in claims if claim != "DONE" and reason))
    return body, combined, "; ".join(reasons)


def report(body: str, claim: Outcome | None, reason: str, cut: bool, agent_name: str, model: str) -> tuple[str, Outcome, str]:
    """The system's report under the result. (full text, outcome, reason)."""
    who = f"{agent_name} (local model {model})"
    if claim == "NOT DONE" and len(body) < SUBSTANTIAL_CHARS:
        why = reason or "the model did not say why"
        return body, "NOT DONE", why
    if claim == "NOT DONE":  # it says "not done" but wrote a real result anyway: keep it, say what is missing
        claim = "PARTLY DONE"
    if cut:
        why = f"the answer reached the length limit (~{NUM_PREDICT} tokens) and was cut off"
        if claim == "PARTLY DONE" and reason:
            why = f"{reason}; also {why}"
        outcome: Outcome = "PARTLY DONE"
    elif claim == "PARTLY DONE":
        outcome, why = "PARTLY DONE", reason or "the model did not say what is missing"
    else:
        outcome, why = "DONE", ""
    if outcome == "DONE":
        line = f"**DONE** — {who} wrote the result above. It is saved as this task's output. Nobody checked it yet."
    else:
        line = f"**PARTLY DONE** — {who} wrote the part above; it is saved as this task's output. Not done: {why}."
    return f"{body}\n\n---\n{line}", outcome, why


def not_done_error(message: str) -> str:
    """The task's error when Ollama could not do it (one line, plain words)."""
    return f"NOT DONE — {message}"


class OllamaWorker:
    """Synchronous: one task → one non-streamed /api/chat call."""

    def __init__(self, model: str, transport: Any = None) -> None:
        self.model = model
        self._transport = transport  # tests hand in an httpx.MockTransport

    def body(self, agent: AgentContext, task: TaskContext) -> dict[str, Any]:
        return {
            "model": self.model,
            "stream": False,
            "keep_alive": ollama.KEEP_ALIVE,
            "options": {"num_ctx": ollama.NUM_CTX, "num_predict": NUM_PREDICT},
            "messages": [
                {"role": "system", "content": role_prompt(agent)},
                {"role": "user", "content": task_message(task)},
            ],
        }

    def work(self, agent: AgentContext, task: TaskContext) -> WorkResult:
        """Raises ProviderError (plain words) when Ollama cannot do it."""
        started = time.perf_counter()
        try:
            with httpx.Client(
                base_url=ollama.BASE_URL,
                timeout=httpx.Timeout(TIMEOUT_SECONDS, connect=3.0),
                transport=self._transport,
                trust_env=False,
            ) as client:
                response = client.post("/api/chat", json=self.body(agent, task))
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise ollama._not_running() from None
        except httpx.TimeoutException:
            raise ProviderError(
                "timeout",
                f"Ollama took longer than {TIMEOUT_SECONDS:.0f} seconds for this task (timeout). The PC may be busy "
                "or short of free RAM; retry later, or close some Chrome tabs.",
            ) from None
        except httpx.TransportError:
            raise ProviderError("unavailable", "The connection to Ollama broke off.") from None
        seconds = time.perf_counter() - started
        if response.status_code != 200:
            raise ollama._error_for(response.status_code, response.content, self.model)
        try:
            data = response.json()
        except ValueError:
            raise ProviderError("unavailable", "Ollama answered with something unexpected.") from None
        if not isinstance(data, dict):
            raise ProviderError("unavailable", "Ollama answered with something unexpected.")
        if data.get("error"):
            raise ollama._error_for(500, str(data["error"]), self.model)
        text = str((data.get("message") or {}).get("content") or "").strip()
        body, claim, reason = split_status(text)
        if not body and claim != "NOT DONE":
            raise ProviderError("empty", "Ollama sent an empty answer, so there is no result.")
        cut = data.get("done_reason") == "length"
        full, outcome, why = report(body, claim, reason, cut, agent.display_name, self.model)
        log.info("agent work: %s answered in %.1f s (%s)", self.model, seconds, outcome)
        return WorkResult(text=full, outcome=outcome, reason=why, model=self.model, seconds=seconds)


def with_draft(calls: tuple[ToolRequest, ...], draft: str) -> tuple[ToolRequest, ...]:
    """A send-message request carries the model's draft as its body (still needs approval)."""
    out: list[ToolRequest] = []
    for call in calls:
        if call.tool == "message.send_external" and draft.strip():
            out.append(ToolRequest(call.tool, {**call.args, "body": draft.strip()[:4000]}, call.reason))
        else:
            out.append(call)
    return tuple(out)
