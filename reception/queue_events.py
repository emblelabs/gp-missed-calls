"""Synthetic Asterisk queue_log exercise. No phone, calendar, task or network access."""
import re
from typing import Iterable


def _seconds(field):
    return re.fullmatch(r"0|[1-9][0-9]{0,5}", field)


def _position(field):
    return re.fullmatch(r"[1-9][0-9]{0,3}", field)


def _event(fields):
    """Keep only validated, fictional event data. Any other shape holds the call."""
    if len(fields) < 5 or not re.fullmatch(r"[1-9][0-9]{9}", fields[0]):
        return None
    member, event, *args = fields[3:]
    timestamp = int(fields[0])
    if event == "ENTERQUEUE" and member == "NONE":
        if (len(args) in (3, 4) and args[:2] == ["", ""] and _position(args[2])
                and (len(args) == 3 or args[3] == "")):
            return event, timestamp, int(args[2]), len(args)
    if len(args) != 3:
        return None
    a, b, c = args
    if event == "ABANDON" and member == "NONE":
        if _position(a) and _position(b) and _seconds(c):
            return event, timestamp, int(a), int(b), int(c)
    if member == "PJSIP/desk-" + fields[2][-1]:
        if event == "CONNECT" and _seconds(a) and re.fullmatch(r"bridge-[0-9]{3}", b) and _seconds(c):
            return event, timestamp, int(a), b, int(c)
        if event in ("COMPLETECALLER", "COMPLETEAGENT") and _seconds(a) and _seconds(b) and _position(c):
            return event, timestamp, int(a), int(b), int(c)
    return None


def _classify(events):
    # Input is in source order within each practice, apart from exact redelivery.
    if None in events or len(events) not in (2, 3) or events[0][0] != "ENTERQUEUE":
        return "held"
    _, start, original, _ = events[0]
    second = events[1]
    if len(events) == 2 and second[0] == "ABANDON":
        _, end, position, entered_at, wait = second
        if entered_at == original and position <= original and end - start == wait:
            return "candidates"
    if len(events) == 3 and second[0] == "CONNECT" and events[2][0] in ("COMPLETECALLER", "COMPLETEAGENT"):
        _, connected, hold, _, ring = second
        _, end, held, talk, entered_at = events[2]
        if original == entered_at and ring <= hold == held == connected - start and end - connected == talk:
            return "answered"
    return "held"


def audit(lines: Iterable[str]) -> dict:
    """Check a complete, fictional batch before releasing any candidate to the caller."""
    grouped = {}
    duplicates = 0
    for line in lines:
        if not isinstance(line, str) or len(line) > 256:
            raise ValueError("Expected a short fictional queue log line")
        fields = line.removesuffix("\n").removesuffix("\r").split("|")
        if (len(fields) < 3 or fields[2] not in ("practice-a", "practice-b")
                or not re.fullmatch(r"demo-[0-9]{3}", fields[1])):
            raise ValueError("Cannot assign this batch to the fictional call keys")
        events = grouped.setdefault((fields[2], fields[1]), [])
        event = _event(fields)
        if event is not None and event in events:
            duplicates += 1
        else:
            events.append(event)

    result = {"candidates": [], "held": 0, "answered": 0, "duplicate_rows": duplicates}
    for (practice, call), events in grouped.items():
        outcome = _classify(events)
        if outcome == "candidates":
            result["candidates"].append({"practice": practice, "call": call})
        else:
            result[outcome] += 1
    return result


def candidates(lines: Iterable[str]) -> list[dict]:
    """One opaque queue/call pair per clear abandonment. This cannot infer consent."""
    return audit(lines)["candidates"]
