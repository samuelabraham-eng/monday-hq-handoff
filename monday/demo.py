"""Stateless demo bridge from typed commands to dashboard panel data.

The browser owns selection, undo and history. Only the local parsers run here.
Compare starts with rows to make the follow-up easy to exercise. An explicit
graph request starts with bars. The full app may chart comparisons immediately.
"""
from __future__ import annotations

import re

from . import room_first_view, room_history, room_surface, room_visual, router


_HELP = "Try “Compare North 12 hours and South 8 hours” or “Make a checklist with lens, lights and tripod”."
_CHART_HINT = "Use at least two exact values with matching units, like “Graph North 12 hours and South 8 hours”."
_GRAPH = re.compile(r"\b(?:chart|graph|plot|visuali[sz]e)\b")


def _answer(card, chart=None):
    return {"answer": {
        "kind": "answer", "public": True, "card": card, "chart": chart,
        "title": card["title"], "summary": card["summary"], "rows": card["rows"],
    }}


def _visible_card(selected):
    """Rebuild just the public text fields. Drop preview and transport metadata."""
    if not isinstance(selected, dict) or selected.get("public") is not True:
        return None
    card = selected.get("card")
    if (not isinstance(card, dict) or selected.get("kind") != "answer"
            or selected.get("preview") or card.get("kind") not in
            ("comparison", "answer", "checklist", "outline")):
        return None
    rows = card.get("rows")
    title, summary = card.get("title"), card.get("summary", "")
    if (not isinstance(title, str) or not isinstance(summary, str)
            or not isinstance(rows, list) or len(rows) > 6
            or any(not isinstance(row, dict) or not isinstance(row.get("label"), str)
                   or not isinstance(row.get("detail"), str) for row in rows)):
        return None
    return {"kind": card["kind"], "title": title, "summary": summary,
            "rows": [{"label": r["label"], "detail": r["detail"]} for r in rows]}


def respond(text: str, surface: dict, selected: dict | None) -> dict:
    """Return one answer, transform, notice, navigation delta or dismiss flag."""
    if not isinstance(text, str) or not text.strip() or len(text) > 600:
        return {"notice": _HELP}
    request = router.directed_text(text)
    words = router.normalize(request)
    if (router.close_out_command(request) or router.DISMISS_RE.fullmatch(words)
            or words in ("close", "close it", "dismiss", "back to dashboard", "show dashboard")):
        return {"dismiss": True}
    view = room_surface.Surface.read(surface)
    if view.kind in ("private", "preview", "working"):
        return {"notice": "Select a public answer first."}
    if direction := room_history.step(request):
        return {"navigate": direction}

    # Fresh values take precedence even if their labels match the active card.
    card = room_first_view.first_view(request)
    if card and card["kind"] == "checklist":
        return _answer(card)
    if chart := room_visual.chart_data(card):
        return _answer(card, chart if _GRAPH.search(words) else None)

    prior = _visible_card(selected)
    if not view.kind and prior:
        view = room_surface.Surface.read({"kind": "answer", "title": prior["title"],
                                          "labels": [row["label"] for row in prior["rows"]]})
    edit = room_surface.edit(request, view)
    if router.visual_followup(request, allow_specific_format=False) or (edit and edit["op"] == "chart"):
        if not prior or (view.kind == "answer" and view.title
                         and router.normalize(view.title) != router.normalize(prior["title"])):
            return {"notice": "Select a comparison first. " + _HELP}
        if chart := room_visual.chart_data(prior):
            return _answer(prior, chart)
        if re.search(r"\b(?:graph|plot|chart)\b", words) or len(prior["rows"]) < 2:
            return {"notice": _CHART_HINT}
        edit = {"op": "grid", "target": "primary"}
    if edit:
        if edit["op"] in ("unsupported_style", "compose"):
            return {"notice": "Try “Make the title blue”, “Make it bigger” or “Undo that”."}
        if view.surface_id:
            edit = {**edit, "surfaceId": view.surface_id}
        return {"transform": edit}

    if _GRAPH.search(words):
        return {"notice": _CHART_HINT}
    if card and card["kind"] != "outline":
        return _answer(card)
    return {"notice": _HELP}
