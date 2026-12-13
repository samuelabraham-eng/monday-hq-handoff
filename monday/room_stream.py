"""Read only finished public fields from the current Codex final-answer item."""
import json

_DECODER = json.JSONDecoder()
_LIMIT = 8192
_KEYS = {"summary", "kind", "title"}
_KINDS = {"comparison", "answer", "checklist", "outline"}


def _text(value, limit):
    return (isinstance(value, str) and 0 < len(value.strip()) <= limit
            and all(c.isprintable() and c not in "<>" for c in value))


def _field(data):
    value, end = _DECODER.raw_decode(data)
    rest = data[end:].lstrip()
    if not rest or rest[0] not in ",}]":
        raise ValueError("Field not complete")
    return value, rest


def _partial(data):
    # Only consider the top-level schema prefix, never search strings, attachments,
    # tool output, or embedded JSON for apparent fields.
    data = data.lstrip()
    if not data.startswith("{"):
        return
    data = data[1:].lstrip()
    card = {}
    for _ in range(3):
        key, end = _DECODER.raw_decode(data)
        data = data[end:].lstrip()
        if key not in _KEYS or key in card or not data.startswith(":"):
            return
        value, data = _field(data[1:].lstrip())
        if not _text(value, {"summary": 350, "title": 90, "kind": 10}[key]):
            return
        if key == "kind" and value not in _KINDS:
            return
        card[key] = value.strip()
        if data[0] not in ",}":
            return
        if data[0] == "}":
            break
        data = data[1:].lstrip()
    if card.keys() != _KEYS:
        return
    rows = []
    yield dict(card, rows=[])
    key, end = _DECODER.raw_decode(data)
    data = data[end:].lstrip()
    if key != "rows" or not data.startswith(":"):
        return
    data = data[1:].lstrip()
    if not data.startswith("["):
        return
    data = data[1:].lstrip()
    while data and data[0] == "{" and len(rows) < 6:
        row, data = _field(data)
        if (data[0] not in ",]" or not isinstance(row, dict) or row.keys() != {"label", "detail"}
                or not _text(row["label"], 72) or (row["detail"] != "" and not _text(row["detail"], 220))):
            return
        rows.append(row)
        yield dict(card, rows=list(rows))
        if data[0] == "]":
            return
        data = data[1:].lstrip()


class ScreenStream:
    """A new instance per final item. Coalesce chunks and stop at the card boundary."""

    def __init__(self):
        self.prefix = ""
        self.displayed = -1

    def feed(self, part):
        if len(self.prefix) >= _LIMIT or self.displayed == 6:
            return
        part = part[:_LIMIT - len(self.prefix)]
        self.prefix += part
        if not any(mark in part for mark in (",", "}", "]")):
            return
        latest = None
        try:
            for card in _partial(self.prefix):
                if len(card["rows"]) > self.displayed:
                    latest = card
        except (TypeError, ValueError, RecursionError):
            # JSON may end halfway through a token. Revisit on the next chunk.
            pass
        if latest:
            self.displayed = len(latest["rows"])
            return latest
