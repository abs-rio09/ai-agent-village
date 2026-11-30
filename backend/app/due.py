"""When is it due? A small, strict parser for "remind me …" times (DEV-TASK-01).

Understood (English, lower or upper case), in the village's timezone (Asia/Dhaka by default):
    in 2 hours · in 30 minutes · in an hour · in half an hour · in 3 days
    today / tonight / tomorrow / day after tomorrow / (on) friday / next friday   + a time
    at 10am · at 10:30 pm · 9am · at 14:00 · at noon · at midnight
    at 8 + "morning" / "evening" / "afternoon" / "tonight" (to tell am from pm)
    a time alone ("at 10am") means the next 10:00 — today, or tomorrow when it has passed

Never guessed (the caller asks the owner instead — `question` is set):
    a day without a time ("tomorrow", "on friday"), an hour without am/pm ("at 7"),
    vague words ("later", "soon", "next week", "this evening"), an impossible time ("at 25").

No time words at all → no due date and no question.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_SHORT = {"mon": 0, "tue": 1, "tues": 1, "wed": 2, "thu": 3, "thur": 3, "thurs": 3, "fri": 4, "sat": 5, "sun": 6}
_NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30}

_RELATIVE = re.compile(
    r"\bin\s+(?:(half\s+an?)\s+(hour)|(\d{1,4}|an?|one|two|three|four|five|six|ten|fifteen|twenty|thirty)\s*"
    r"(minutes?|mins?|hours?|hrs?|h|days?))\b"
)
_CLOCK = re.compile(r"\b(?:at\s+)?(\d{1,2})(?:[:.](\d{2}))?\s*(a\.?m\.?|p\.?m\.?)(?![a-z])")
_AT = re.compile(r"\bat\s+(\d{1,2})(?:[:.](\d{2}))?(?![\d:.]*\s*(?:a\.?m|p\.?m))\b")
_NOON = re.compile(r"\b(?:at\s+)?(noon|midday|midnight)\b")
_DAY_AFTER = re.compile(r"\bday after tomorrow\b")
_TOMORROW = re.compile(r"\b(tomorrow|tmrw|tmr)\b")
_TODAY = re.compile(r"\btoday\b")
_TONIGHT = re.compile(r"\btonight\b")
_WEEKDAY = re.compile(r"\b(?:(next|this)\s+|on\s+)?(" + "|".join(WEEKDAYS) + r")\b")
_WEEKDAY_SHORT = re.compile(r"\bon\s+(" + "|".join(_SHORT) + r")\b")
_PM_WORDS = re.compile(r"\b(evening|afternoon|tonight|night)\b")
_AM_WORDS = re.compile(r"\b(morning)\b")
_VAGUE = re.compile(r"\b(later|soon|sometime|next week|next month|this evening|this morning|this afternoon|in the evening|in the morning|in the afternoon|weekend)\b")

EXAMPLE = "“remind me to call Rahim tomorrow at 9am” or “… in 2 hours”"


@dataclass(frozen=True)
class Due:
    due_at: datetime | None = None  # naive UTC
    question: str | None = None  # set when time words were found but the time is not clear


def _ask(what: str) -> Due:
    return Due(question=f"{what} Send the reminder again with a clear time, for example {EXAMPLE}. I did not guess one.")


def _to_utc(day: date, clock: time, tz: ZoneInfo) -> datetime:
    return datetime.combine(day, clock, tzinfo=tz).astimezone(UTC).replace(tzinfo=None)


def _clock(text: str) -> tuple[time | None, str | None]:
    """(time, None), (None, None) when the text names no time, or (None, problem)."""
    if found := _NOON.search(text):
        return (time(0, 0) if found.group(1) == "midnight" else time(12, 0)), None
    found = _CLOCK.search(text)
    meridiem = None
    if found:
        meridiem = "pm" if found.group(3).startswith("p") else "am"
    else:
        found = _AT.search(text)
    if not found:
        return None, None
    hour, minute = int(found.group(1)), int(found.group(2) or 0)
    if minute > 59 or hour > 23 or (meridiem and not 1 <= hour <= 12):
        return None, f"I could not read the time “{found.group(0).strip()}”."
    if meridiem is None and 1 <= hour <= 12:
        if _PM_WORDS.search(text):
            meridiem = "pm"
        elif _AM_WORDS.search(text):
            meridiem = "am"
        else:
            return None, f"“{found.group(0).strip()}” — is that am or pm?"
    if meridiem == "pm" and hour < 12:
        hour += 12
    elif meridiem == "am" and hour == 12:
        hour = 0
    return time(hour, minute), None


def parse_due(text: str, now: datetime, tz: ZoneInfo) -> Due:
    """The due time named in `text`. `now` is naive UTC; the result is naive UTC."""
    lowered = " ".join(text.lower().split())
    if found := _RELATIVE.search(lowered):
        if found.group(1):
            delta = timedelta(minutes=30)
        else:
            raw, unit = found.group(3), found.group(4)
            amount = int(raw) if raw.isdigit() else _NUMBERS[raw]
            if unit.startswith("m"):
                delta = timedelta(minutes=amount)
            elif unit.startswith("h"):
                delta = timedelta(hours=amount)
            else:
                delta = timedelta(days=amount)
        if delta <= timedelta(0) or delta > timedelta(days=366):
            return _ask("That is not a time I can set.")
        return Due(due_at=now + delta)

    local_now = now.replace(tzinfo=UTC).astimezone(tz)
    clock, problem = _clock(lowered)
    if problem:
        return _ask(problem)

    day: date | None = None
    day_words = ""
    weekday_match = _WEEKDAY.search(lowered)
    short_match = _WEEKDAY_SHORT.search(lowered)
    if _DAY_AFTER.search(lowered):
        day, day_words = local_now.date() + timedelta(days=2), "the day after tomorrow"
    elif _TOMORROW.search(lowered):
        day, day_words = local_now.date() + timedelta(days=1), "tomorrow"
    elif _TODAY.search(lowered) or _TONIGHT.search(lowered):
        day, day_words = local_now.date(), "tonight" if _TONIGHT.search(lowered) else "today"
    elif weekday_match or short_match:
        index = WEEKDAYS.index(weekday_match.group(2)) if weekday_match else _SHORT[short_match.group(1)]  # type: ignore[union-attr]
        ahead = (index - local_now.weekday()) % 7
        if ahead == 0 and not (clock is not None and _to_utc(local_now.date(), clock, tz) > now):
            ahead = 7  # "on friday" said on a Friday: today only if that time is still ahead
        day = local_now.date() + timedelta(days=ahead)
        day_words = f"on {WEEKDAYS[index].capitalize()}"

    if clock is None:
        if day is not None:
            return _ask(f"What time {day_words}?")
        if _VAGUE.search(lowered):
            return _ask("When exactly?")
        return Due()
    if day is None:  # a time alone: the next one
        due = _to_utc(local_now.date(), clock, tz)
        return Due(due_at=due if due > now else _to_utc(local_now.date() + timedelta(days=1), clock, tz))
    due = _to_utc(day, clock, tz)
    if due <= now:
        return _ask(f"{clock:%H:%M} {day_words} has already passed.")
    return Due(due_at=due)


def describe(due_at: datetime, tz: ZoneInfo) -> str:
    """"Tue 02 Dec, 09:00 (Asia/Dhaka)" for a naive UTC due time."""
    local = due_at.replace(tzinfo=UTC).astimezone(tz)
    return f"{local:%a %d %b, %H:%M} ({tz.key})"
