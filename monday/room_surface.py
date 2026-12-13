"""Transient native display state and a small vocabulary of reversible screen operations.

Targets come from the rendered answer. No model can supply code, a DOM selector,
a file path or a new permission. A substantive rewrite is a separate read-only turn.
"""
from dataclasses import dataclass
import json
import re

from . import room_style, router


# Only fixed navigation labels. Tile values, account details and to-dos stay on the board.
_BOARD_LABELS = (
    "Dashboard", "Clock", "Time", "Date", "Monday HQ", "Studio Bookings",
    "Inquiries", "Next Confirmed Shoot", "Try Monday", "HQ Status", "Systems", "Connections",
    "Test cases", "Today", "Alerts", "Recent Updates",
)
_SURFACE_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.I)


def _clean(value, cap):
    if not isinstance(value, str):
        return ""
    return " ".join(value[:cap].split()) if not any(c in value[:cap] for c in "<>") else ""


@dataclass(frozen=True)
class Surface:
    kind: str = ""
    title: str = ""
    summary: str = ""
    labels: tuple[str, ...] = ()
    pages: bool = False
    surface_id: str = ""

    @classmethod
    def read(cls, data):
        if not isinstance(data, dict):
            return cls()
        kind = data.get("kind")
        surface_id = data.get("surfaceId")
        if not isinstance(surface_id, str) or not _SURFACE_ID.fullmatch(surface_id):
            surface_id = ""
        if kind == "board":
            labels = data.get("labels")
            return cls(kind, labels=tuple(v for v in _BOARD_LABELS if isinstance(labels, list) and v in labels[:24]),
                       surface_id=surface_id)
        if kind in ("private", "preview", "working"):
            # In particular, never read the board, a message draft, a bank
            # panel, a permission request, or the contents of a preview.
            return cls(kind, surface_id=surface_id)
        if kind not in ("reply", "clock", "answer", "catalog"):
            return cls()
        labels = data.get("labels")
        labels = tuple(filter(None, (_clean(v, 80) for v in labels[:12]))) if isinstance(labels, list) else ()
        return cls(kind, _clean(data.get("title"), 120), _clean(data.get("summary"), 580),
                   labels, data.get("pages") is True, surface_id)

    def reference(self, history):
        if self.kind == "board" or not (self.title or self.summary or self.labels):
            return None
        data = {"view": self.kind, "title": self.title, "summary": self.summary, "labels": self.labels}
        if self.kind in ("answer", "catalog") and history.items:
            selected = history.items[history.index]
            if (self.title and router.normalize(self.title) == router.normalize(selected.card.title)
                    and (details := selected.reference())):
                data["data"] = json.loads(details)
        value = json.dumps(data, ensure_ascii=False)
        if len(value) > 6000:
            data.pop("data", None)
            value = json.dumps(data, ensure_ascii=False)
        return value

    def target(self, words):
        # Prefer actual visible labels over generic role names. Match whole
        # words and keep the longest option when e.g. "sales" and "net sales" coexist.
        for label in sorted(self.labels, key=len, reverse=True):
            key = router.normalize(label)
            if key and f" {key} " in f" {words} ":
                return label
        if self.kind == "board" and re.search(r"\btime\b", words):
            return "Clock"
        for role, pattern in _ROLES:
            if pattern.search(words):
                return role
        if self.kind == "reply" and self.summary:
            return _reply_target(words, self.summary)
        return "primary"


_ROLES = [
    ("all", re.compile(r"\b(?:everything|all|entire|whole|both)\b")),
    ("title", re.compile(r"\b(?:title|heading|headline|header)\b")),
    ("body", re.compile(r"\b(?:body|description|details|paragraph|subtitle|summary|rows)\b")),
]
_LEAD = re.compile(r"^(?:(?:(?:ok|okay|yeah|actually|please|just|now|instead|then|and|also)|"
                   r"(?:(?:could|can|would|will) you|i (?:want|need) you to|lets|how about|would you mind)) )+")
_CHECK = re.compile(r"(?:(?:can|could|do|did) you (?:still )?(?:hear|understand) me"
                    r"|are you (?:there|listening|awake|online)|(?:is )?(?:the |my |your )?"
                    r"(?:mic|microphone) (?:check|working|on)|(?:sound|audio) check)"
                    r"(?: (?:okay|ok|now|yet|clearly|at all|right now|from here|this time|again))*")
_EXTERNAL = re.compile(r"\b(?:send|message|order|buy|book|save|edit the file|file|html|code|source|"
                       r"website|permanent(?:ly)?|default|from now on|every time|update yourself|install|"
                       r"download|email|export|delete|open|deploy|publish|run|charge|budget|salary|paycheck|"
                       r"volume|brightness|transfer|timer|alarm|password|permission|full access)\b")
_REFER = re.compile(r"\b(?:it|this|that|these|those|them|its|same|above|last answer|on screen|on the screen)\b")
_STYLE = re.compile(r"\b(?:font|typeface|typography|layout|screen|readable|legible|emphasize|"
                    r"spacing|contrast|color|colour|bold|visually|title|heading|headline|text|"
                    r"answer|reply|format|card|rows?|on the tv|display|size|look like)\b")
_DIRECT = re.compile(r"^(?:make|making|show|turn|change|adjust|scale|resize|put|give|do|set|use|switch|"
                     r"increase|decrease|reduce|raise|lower|bump|blow|take|let|display|expand|"
                     r"bring|move|enlarge|shrink|zoom|magnify|grow|highlight|focus|isolate|"
                     r"transform|reformat|format|arrange|rearrange|redraw|render|present|rework)\b")
_REWRITE = re.compile(r"^(?:simplify|shorten|condense|rephrase|rewrite|summari[sz]e|translate|"
                      r"reword|reorganize|break down|break|split|group|sort|reorder|rank|"
                      r"organize|trim|lay out|visuali[sz]e|redesign|strip|remove|hide|keep)\b")
# These primitives describe geometry, independent of the subject of the reply.
_GEOMETRY = [
    ("larger", r"bigger|larger|taller|huge|gigantic|massive|enlarge|expand|zoom in|blow up|double|"
               r"(?:really |very |super )?(?:big|large)|(?:more|extra) prominent|"
               r"magnify|grow|increase|scale up|bump up|too (?:small|tiny)|more legible|"
               r"easier to (?:see|read)|(?:can barely|cant|cannot|hard to) (?:read|see)|"
               r"fill (?:up )?(?:the )?(?:screen|tv)"),
    ("smaller", r"smaller|shrink|reduce|downsize|decrease|scale down|zoom out|more compact|half the size|"
                r"too (?:big|large|huge)"),
    ("focus", r"focus on|isolate|highlight|full screen|fullscreen|center|centre|front and center"),
]
_GEOMETRY = [(op, re.compile(r"\b(?:" + pattern + r")\b")) for op, pattern in _GEOMETRY]
_JOIN = re.compile(r"\b(?:and(?: then| also)?|then)\b")
_FORMAT_SOURCE = re.compile(
    r"^(?:show|give|make|build|create|display|draw)(?: me)? (?:a |an |the )?"
    r"(?:(?:bar|line|pie|scatter) )?(?:chart|graph|plot|list|table|grid|checklist|timeline|diagram|visual)"
    r" (?:of|about|for|from|using|based on) (.+)$"
)
_DISPLAY_SOURCE = re.compile(
    r"(?:it|this|that|these|those|(?:the |my |your |this |that |those |these )?"
    r"(?:last |prior |previous |displayed |visible )?"
    r"(?:answers?|results?|responses?|data|numbers|findings|list|comparison|card))"
)
_FORMAT = {"chart":"chart","graph":"chart","plot":"chart","bars":"chart",
           "list":"list","rows":"list","bullets":"list","table":"list",
           "grid":"grid","tiles":"grid","cards":"grid","columns":"grid"}
_REFUSAL = re.compile(r"\b(?:dont|never|stop|do not|without|except|instead of|rather than|didnt|did not|wasnt|hasnt|not)\b")
_STYLE_SURFACES = {"answer", "reply", "clock", "catalog", "board"}
_STYLE_TARGETS = {"all", "title", "body"}
_COMBINABLE = {"larger", "smaller", "focus", "style"}
_MAX_STYLE_STEPS = 4


def mic_check(text):
    words = router.normalize(text)
    return bool(_CHECK.fullmatch(re.sub(r"^(?:hey |please |ok |okay )+", "", words)))


def references_view(text):
    return bool(_REFER.search(router.normalize(text)))


def _reply_target(words, summary):
    displayed = f" {router.normalize(summary)} "
    for _, pattern in _GEOMETRY:
        for match in pattern.finditer(words):
            before = _DIRECT.sub("", words[:match.start()]).strip()
            after = words[match.end():].strip()
            if bool(before) == bool(after):
                continue
            candidate = re.sub(r"^(?:the (?:words?|phrase|name) |the |my )", "", before or after).strip()
            if (2 <= len(candidate) <= 80 and not _REFER.fullmatch(candidate)
                    and f" {candidate} " in displayed):
                return candidate
    return "primary"


def _compound_parts(words, view):
    phrases = ["front and center", *(router.normalize(label) for label in view.labels)]
    if view.kind == "reply":
        phrases.append(_reply_target(words, view.summary))
    protected = [match.span() for phrase in phrases if _JOIN.search(phrase)
                 for match in re.finditer(rf"\b{re.escape(phrase)}\b", words)]
    parts = []
    start = 0
    for match in _JOIN.finditer(words):
        if any(left <= match.start() < right for left, right in protected):
            continue
        parts.append(words[start:match.start()].strip())
        start = match.end()
    parts.append(words[start:].strip())
    return parts


def edit(text, view):
    """Return a local display command, a grounded 'compose' request, or None."""
    words = router.normalize(text)
    if len(words) > 300 or _EXTERNAL.search(words):
        return None
    words = re.sub(r" (?:please|for me|thanks|thank you)$", "", _LEAD.sub("", words))
    if not words or _REFUSAL.search(words) or words.startswith("no "):
        return None
    if source_request := _FORMAT_SOURCE.fullmatch(words):
        source = re.sub(r" (?:here|on (?:the |my )?(?:screen|tv))$", "", source_request[1])
        labels = {router.normalize(label) for label in view.labels}
        visible_label = source in labels and not source.startswith(("my ", "our "))
        if not (_DISPLAY_SOURCE.fullmatch(source) or visible_label):
            return None

    parts = _compound_parts(words, view)
    if not _REWRITE.match(words) and (style := _style_edit(parts, view)):
        return style
    if not view.kind:
        return None
    if len(parts) > 1 and any(pattern.search(words) for _, pattern in _GEOMETRY):
        if len(parts) == 2:
            steps = [_single_edit(part, view) for part in parts]
            if all(step and step["op"] in ("larger", "smaller", "focus") for step in steps):
                return {"op": "sequence", "steps": steps}
        return None
    return _single_edit(words, view)


def _style_edit(parts, view):
    """Group compatible gestures so the renderer can validate and undo them together."""
    steps = []
    target = "all"
    requested_style = False
    for part in parts:
        step = room_style.parse(part, target)
        requested_style = requested_style or step is not None
        if step is None:
            step = _single_edit(part, view)
        if step and step["target"] in _STYLE_TARGETS:
            target = step["target"]
        steps.append(step)
    if not requested_style:
        return None
    unsupported = {"op": "unsupported_style", "target": target}
    if (view.kind not in _STYLE_SURFACES or len(steps) > _MAX_STYLE_STEPS
            or any(not step or step["op"] not in _COMBINABLE for step in steps)):
        return unsupported

    batch = []
    for step in steps:
        previous = batch[-1] if batch else None
        if (previous and previous["op"] == step["op"] == "style"
                and previous["target"] == step["target"]):
            styles = {**previous["style"], **step["style"]}
            if any(styles[key] != value for key, value in previous["style"].items()):
                return unsupported
            batch[-1] = {**previous, "style": styles}
        else:
            batch.append(step)
    return batch[0] if len(batch) == 1 else {"op": "sequence", "steps": batch}


def _single_edit(words, view):
    direct = bool(_DIRECT.match(words))
    refers = bool(_REFER.search(words))
    styled = bool(_STYLE.search(words))
    target = view.target(words)
    known = target in view.labels
    if re.fullmatch(r"undo(?: (?:that|it|the last change|last change))?|go back one step", words):
        return {"op":"undo", "target":"all"}
    if re.fullmatch(r"(?:(?:go )?back to (?:the )?(?:normal|original)(?: size| view| layout)?|"
                    r"(?:reset|restore) (?:the )?(?:size|zoom|layout|view|display|screen|formatting|font size))", words):
        return {"op":"reset", "target":"all"}
    if view.pages and re.fullmatch(r"(?:next|previous) page", words):
        return {"op":words.split()[0], "target":"primary"}
    if re.match(r"^(?:what|when|where|why|who|how|is|does|are|which|find|search|tell me)\b", words):
        return None
    # A new subject ("make a bigger logo") isn't an edit of the selected item.
    if re.match(r"^(?:make|show|design|create|draw|give)(?: me)? (?:a|an|some|new) ", words) and not (refers or known):
        return None
    if re.search(r"\b(?:and then|and also|and (?:tell|write|find|add|give|call|create|check))\b", words):
        return None
    # Negative feedback describes the current state, not the requested state.
    if re.search(r"\btoo (?:large|big|huge)\b", words):
        return {"op":"smaller", "target":target}
    for op, pattern in _GEOMETRY:
        match = pattern.search(words)
        if not match:
            continue
        if (styled or refers or known or target != "primary" or match.start() == 0
                or words.startswith(("i cant ", "i can barely ", "i cannot ", "even ", "a little "))):
            if op in ("larger","smaller") and match[0] in ("increase","decrease","reduce","grow","expand"):
                if not (styled or refers or known or "size" in words):
                    return None
            strong = re.search(r"\b(?:twice|double|much|way|lot|huge|massive|really|giant|fill)\b", words)
            return {"op":op, "target":target, "amount":2 if strong else 1}
    if not re.search(r"\b(?:pie|line chart|scatter|timeline|mind map|checklist)\b", words):
        fmt = next((v for k,v in _FORMAT.items() if re.search(rf"\b{k}\b", words)), None)
        if fmt and ((refers or known) and (direct or _REWRITE.match(words))
                    or re.fullmatch(r"(?:show (?:me )?)?(?:a )?(?:bar )?(?:chart|graph|list|grid)(?: view)?", words)):
            return {"op":fmt, "target":target}
    if router.visual_followup(words, allow_specific_format=False):
        return {"op":"grid" if not re.search(r"\b(?:graph|chart|plot)\b", words) else "chart", "target":target}
    layout = re.search(r"\b(?:into|as|simpler|cleaner|shorter|concise|visual|readable|columns|points|steps|look)\b", words)
    change_style = styled and (refers or known or not words.startswith(("show ", "give ", "use ")))
    edit_existing = (refers or known or styled) and (_REWRITE.match(words) or direct and (change_style or layout))
    feedback = re.match(r"^(?:less text|just the|only the|too much text|more visual|more concise)\b", words)
    if (edit_existing or feedback
            or refers and re.search(r"\b(?:should be|would look|needs to be|breathing room)\b", words)):
        return {"op":"compose", "target":target}
    return None
