"""Recurring reminders from the chat (DEV-WORK-03): a small, strict parser.

Understood (English; the time rules are those of app.due — am/pm or 24 h, "night"/"evening" make
an hour without am/pm a pm hour, "morning" an am hour):
    every day at 9pm · daily at 21:00 · every night at 10 · every morning at 7am
    every monday at 8am · every friday at 5:30 pm            (once a week)
    every 2 hours · every 30 minutes · every hour            (from now on)

Never guessed — `question` is set and nothing is created:
    a day without a time ("every day", "every monday"), an hour without am/pm ("every day at 7"),
    an interval under MIN_MINUTES, or "every …" words that are not understood ("every weekend").
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.due import _clock, _SHORT, WEEKDAYS

MIN_MINUTES = 5  # a reminder more often than this would only be noise
MAX_MINUTES = 7 * 24 * 60
EXAMPLES = "“remind me every day at 9pm to take my medicine”, “every Monday at 8am …” or “every 2 hours …”"

_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "eight": 8, "ten": 10, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty-five": 45}
_EVERY = re.compile(r"\bevery\b|\bdaily\b", re.I)
_INTERVAL = re.compile(
    r"\bevery\s+(?:(\d{1,4}|" + "|".join(_NUMBER_WORDS) + r")\s+)?(minutes?|mins?|hours?|hrs?)\b", re.I
)
_DAY = re.compile(r"\b(?:every\s+(day|night|morning|evening|afternoon)|daily)\b", re.I)
_WEEK = re.compile(r"\bevery\s+(" + "|".join(WEEKDAYS) + "|" + "|".join(_SHORT) + r")\b", re.I)
_START = re.compile(r"^\s*(?:please\s+)?(?:every\b|daily\b)", re.I)
_REMIND = re.compile(r"^\s*(?:please\s+|pls\s+)?(?:(?:can|could|would|will)\s+you\s+(?:please\s+)?)?remind\s+me\b\s*", re.I)
_TIME_PHRASE = re.compile(
    r"\b(?:at\s+)?\d{1,2}(?:[:.]\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)(?![a-z])|\bat\s+\d{1,2}(?:[:.]\d{2})?\b|\b(?:at\s+)?(?:noon|midday|midnight)\b",
    re.I,
)


@dataclass(frozen=True)
class Recurrence:
    trigger_type: str | None = None  # "interval" | "daily"
    interval_minutes: int | None = None
    daily_time: str | None = None  # "HH:MM", village time
    weekday: int | None = None  # 0 = Monday (with "daily": once a week)
    what: str = ""  # what to be reminded of
    question: str | None = None  # set when it is recurring but not clear


def looks_recurring(text: str) -> bool:
    """A reminder message with "every …" / "daily" in it."""
    return bool(_EVERY.search(text))


def starts_recurring(text: str) -> bool:
    """A message that BEGINS with "every …" / "daily" (no "remind me")."""
    return bool(_START.search(text))


def _ask(what: str) -> Recurrence:
    return Recurrence(question=f"{what} Send it again with a clear repeat, for example {EXAMPLES}. I did not guess one.")


def _what(text: str, *spans: tuple[int, int]) -> str:
    """The message without "remind me", the repeat words and the time, tidied up."""
    keep = list(text)
    for start, end in spans:
        for index in range(start, end):
            keep[index] = " "
    rest = _REMIND.sub("", "".join(keep))
    rest = re.sub(r"\s{2,}", " ", rest).strip(" ,.;:-")
    rest = re.sub(r"^(?:to|that|about|of)\s+", "", rest, flags=re.I)
    rest = re.sub(r"\s+(?:to|at|on)$", "", rest, flags=re.I).strip(" ,.;:-")
    return rest


def parse(text: str) -> Recurrence | None:
    """The repeat of a reminder message, None when the message has no repeat words at all."""
    if not looks_recurring(text):
        return None
    lowered = text.lower()
    if found := _INTERVAL.search(text):
        count_word = (found.group(1) or "1").lower()
        count = int(count_word) if count_word.isdigit() else _NUMBER_WORDS.get(count_word, 1)
        minutes = count * (60 if found.group(2).lower().startswith(("h",)) else 1)
        if minutes < MIN_MINUTES:
            return _ask(f"A reminder every {minutes} minute(s) is too often (at least every {MIN_MINUTES} minutes).")
        if minutes > MAX_MINUTES:
            return _ask("That repeat is longer than a week.")
        what = _what(text, found.span())
        if not what:
            return _ask("I could not tell what to remind you of.")
        return Recurrence(trigger_type="interval", interval_minutes=minutes, what=what)
    weekday: int | None = None
    found = _WEEK.search(text)
    if found:
        word = found.group(1).lower()
        weekday = WEEKDAYS.index(word) if word in WEEKDAYS else _SHORT[word]
    else:
        found = _DAY.search(text)
    if found is None:
        return _ask("I could not tell how often to repeat it.")
    part = (found.group(1) or "").lower() if found.re is _DAY else ""
    hint = {"night": " night", "evening": " evening", "afternoon": " afternoon", "morning": " morning"}.get(part, "")
    clock, problem = _clock(lowered + hint)
    if problem:
        return _ask(problem)
    if clock is None:
        when = "every " + (found.group(1) if found.re is _WEEK else "day")
        return _ask(f"“{when}” needs a time, for example “at 9pm”.")
    time_span = _TIME_PHRASE.search(text)
    spans = [found.span()] + ([time_span.span()] if time_span else [])
    what = _what(text, *spans)
    if not what:
        return _ask("I could not tell what to remind you of.")
    return Recurrence(trigger_type="daily", daily_time=f"{clock.hour:02d}:{clock.minute:02d}", weekday=weekday, what=what)
