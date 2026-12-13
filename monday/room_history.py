"""Short-lived native-room result navigation. Never retain a transcript or a live URL."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json

from . import room_visual, router


def step(text):
    if not router.result_navigation(text):
        return 0
    return -1 if "previous" in router.normalize(text).split() else 1


@dataclass(frozen=True)
class Result:
    card: room_visual.Card
    attachment: tuple | None
    payload: dict
    local: bool

    def reference(self):
        card = self.card
        # A skill inventory can have hundreds of entries. Provide the real group
        # totals, not all descriptions or local paths. The catalog remains available.
        data = {"title": card.title[:90], "summary": card.summary[:350]}
        if card.catalog == "skills":
            data.update(total=len(card.rows),
                        providers=Counter(r.group or "Unspecified provider" for r in card.rows),
                        status=Counter(r.status for r in card.rows))
        else:
            data["rows"] = [[r.label[:72], r.detail[:220]] for r in card.rows[:6]]
        value = json.dumps(data, ensure_ascii=False)
        return value if len(value) <= 6000 else None


class History:
    def __init__(self):
        self.clear()

    def clear(self):
        self.items = []
        self.index = -1

    @property
    def position(self):
        return {"index": self.index + 1, "count": len(self.items)}

    def push(self, card, attachment, payload, *, local=False):
        snapshot = dict(payload)
        if snapshot.get("preview"):
            meta = snapshot["preview"]
            snapshot["preview"] = {k: meta[k] for k in ("name", "kind", "presentation") if k in meta}
        self.items.append(Result(card, attachment, snapshot, local))
        # Keep history in RAM only and put a separate ceiling on binary previews.
        while len(self.items) > 6 or (len(self.items) > 1 and
                sum(len(item.attachment[2][1]) for item in self.items if item.attachment) > 12 * 1024 ** 2):
            self.items.pop(0)
        self.index = len(self.items) - 1

    def select(self, direction):
        if self.items:
            self.index = min(len(self.items) - 1, max(0, self.index + direction))
            return self.items[self.index]

    def reference(self):
        if self.items:
            current = self.items[self.index]
            if self.index != len(self.items) - 1 or current.local or current.card.catalog:
                return current.reference()
