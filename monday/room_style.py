"""Parse bounded appearance changes independently of content edits."""
import re


COLORS = {
    name: name for name in
    ("blue", "red", "green", "yellow", "orange", "purple", "pink", "teal",
     "white", "black", "gray", "gold")
}
COLORS["grey"] = "gray"
_OTHER_COLORS = (
    "amber", "azure", "beige", "chartreuse", "coral", "cream", "cyan", "fuchsia", "indigo",
    "ivory", "lavender", "lime", "magenta", "maroon", "mint", "navy", "neon", "ochre", "olive",
    "peach", "plum", "salmon", "silver", "tan", "turquoise", "vermilion", "violet",
)
WEIGHTS = {
    "bold": "bold", "bolder": "bold", "boldface": "bold", "more bold": "bold",
    "heavy weight": "bold", "normal": "normal", "normal weight": "normal",
    "regular": "normal", "regular weight": "normal", "unbold": "normal",
    "light": "light", "light weight": "light", "lighter weight": "light",
}
ALIGNMENTS = {
    "left": "left", "left aligned": "left", "right": "right", "right aligned": "right",
    "center": "center", "centre": "center", "centered": "center", "centred": "center",
    "center aligned": "center", "centre aligned": "center",
}
_ROLES = {
    role: target
    for target, roles in {
        "all": ("it", "this", "that", "them", "these", "those", "everything", "all", "both",
                "text", "words", "screen", "answer", "reply", "result", "card", "display"),
        "title": ("title", "heading", "headline", "header", "title text", "heading text"),
        "body": ("body", "body text", "description", "details", "paragraph", "paragraphs",
                 "subtitle", "summary", "rows", "content"),
    }.items()
    for role in roles
}


def _options(values):
    return "|".join(re.escape(value) for value in sorted(values, key=len, reverse=True))


_ROLE = rf"(?P<role>{_options(_ROLES)})"
_TARGET = (
    rf"(?:all |both )?(?:the |my |your |this |that )?(?:visible |displayed |selected |current )?{_ROLE}"
    r"(?: on (?:the |my )?(?:screen|tv|display|card))?"
)
_VERB = r"(?:make|making|set|change|turn|put|render|style|format|use|switch|color|colour|paint)"
_VALUE_LEAD = r"(?:(?:to be|to|in|with|as|be) )?"
_DECLARATION = re.compile(
    r"(?:the )?(?P<property>(?:text |font |foreground )?(?:color|colour)|"
    r"font weight|weight|(?:text )?alignment|typeface|font family|font style|font size|font|style)"
    rf" {_VALUE_LEAD}(?P<value>.+)"
)
_PROPERTY_OF = re.compile(
    rf"(?:{_VERB} )?(?:the )?(?P<property>(?:text |font )?(?:color|colour)|"
    rf"font weight|weight|(?:text )?alignment|typeface|font family|font style|font size|font)"
    rf" (?:of|for) {_TARGET} {_VALUE_LEAD}(?P<value>.+)"
)
_TARGET_FIRST = re.compile(rf"(?:{_VERB} )?{_TARGET} {_VALUE_LEAD}(?P<value>.+)")
_VALUE_FIRST = re.compile(
    rf"(?:{_VERB} )?(?P<value>{_options({**COLORS, **WEIGHTS, **ALIGNMENTS})}) "
    rf"(?:(?:on|for) )?{_TARGET}"
)
_ALIGN = re.compile(
    rf"align(?: {_TARGET})? (?:to )?(?:the )?(?P<value>.+)"
)
_ALIGN_FIRST = re.compile(
    rf"(?P<value>left|right|center|centre) align(?:ed)?(?: {_TARGET})?"
)
_CENTER_TEXT = re.compile(rf"(?P<value>center|centre) {_TARGET}")
_MODIFIER = re.compile(
    r"(?:italic(?:s|ize|ise)?|underlin(?:e|ed|ing)|strikethrough|"
    r"upper ?case|lower ?case|all caps|small caps|letter spacing|line spacing|line height|"
    r"kerning|tracking|opacity|transparent|glow|gradient|blinking|typeface|font family)"
)
_COLOR_LEAD = re.compile(r"^(?:color|colour|paint)\b")
_VISUAL_STYLE = re.compile(rf"^(?:{_VERB} |align |left align |right align |center align |centre align )")
_PRONOUNS = {"it", "this", "that", "them", "these", "those"}
_RELATIVE_SIZE = re.compile(
    r"(?:(?:a lot|a little|much|really|very|slightly|way) )?"
    r"(?:bigger|larger|smaller|huge|massive|tiny|up|down)"
)
_UNSUPPORTED_APPEARANCE = re.compile(
    r"(?:(?:[a-z]+ ){0,5}(?:font|typeface|background|text shadow|border|gradient)|"
    r"arial|helvetica|times new roman|comic sans|georgia|monospace|sans serif|serif)"
)
_COLOR_EXPRESSION = re.compile(
    r"(?:(?:a|an|the) )?"
    r"(?:(?:bright|brighter|dark|darker|deep|light|lighter|pale|pastel|royal|sky|shade of|slightly|very) ){0,4}"
    rf"(?:{_options((*COLORS, *_OTHER_COLORS))})(?: color| shade)?"
)
_COLOR_LITERAL = re.compile(
    r"(?:rgb|rgba|hsl|hsla) (?:\d+ ){2,3}\d+|[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8}"
)


def _value(prop, value):
    """Validate before emitting any payload. Spoken values never become CSS."""
    if prop:
        if prop.endswith(("color", "colour")):
            key, palette = "color", COLORS
        elif prop.endswith("weight"):
            key, palette = "weight", WEIGHTS
        elif prop.endswith("alignment"):
            key, palette = "align", ALIGNMENTS
        else:
            return None
        return (key, palette[value]) if value in palette else None
    if value in COLORS:
        return "color", COLORS[value]
    if value in WEIGHTS and value not in ("light", "normal"):
        return "weight", WEIGHTS[value]
    if value in ALIGNMENTS and value not in ("left", "right", "center", "centre"):
        return "align", ALIGNMENTS[value]
    return None


def parse(words, inherited_target="all"):
    """Return a style operation, an unsupported-style notice, or no match."""
    role = None
    prop = None
    value = words
    if match := _ALIGN_FIRST.fullmatch(words) or _ALIGN.fullmatch(words):
        role, prop, value = match["role"], "alignment", match["value"]
    elif (match := _CENTER_TEXT.fullmatch(words)) and match["role"] not in _PRONOUNS:
        role, prop, value = match["role"], "alignment", match["value"]
    elif match := _PROPERTY_OF.fullmatch(words):
        role, prop, value = match["role"], match["property"], match["value"]
    elif match := _TARGET_FIRST.fullmatch(words) or _VALUE_FIRST.fullmatch(words):
        role, value = match["role"], match["value"]
    else:
        value = re.sub(rf"^{_VERB} (?:to )?", "", words, count=1)

    value = re.sub(r" instead$", "", value)
    if not prop and (declared := _DECLARATION.fullmatch(value)):
        prop, value = declared["property"], declared["value"]
    if prop in ("font", "font size") and _RELATIVE_SIZE.fullmatch(value):
        return None
    target = _ROLES[role] if role and role not in _PRONOUNS else inherited_target
    if setting := _value(prop, value):
        key, normalized = setting
        return {"op": "style", "target": target, "style": {key: normalized}}
    modifier = bool(_MODIFIER.fullmatch(value))
    unknown_appearance = (
        modifier or _UNSUPPORTED_APPEARANCE.fullmatch(value)
        or _COLOR_EXPRESSION.fullmatch(value) or _COLOR_LITERAL.fullmatch(value)
    )
    if prop or _COLOR_LEAD.match(words) or (role or _VISUAL_STYLE.match(words) or modifier) and unknown_appearance:
        return {"op": "unsupported_style", "target": target}
    return None


# A second, semantic path can select the same bounded primitives for a
# paraphrase. Never deserialize CSS, selectors, markup or actions from a model.
DISPLAY_ROLES = ("all", "title", "body")
DISPLAY_OPERATIONS = ("rewrite", "keep", "grid", "list", "chart", "larger", "smaller",
                      *dict.fromkeys(COLORS.values()), "bold", "light", "normal", "left", "center", "right")


def display_operation(op, target):
    if target not in DISPLAY_ROLES or op not in DISPLAY_OPERATIONS or op in ("rewrite", "keep"):
        return None
    if op in ("grid", "list", "chart", "larger", "smaller"):
        return {"op": op, "target": target}
    key = "color" if op in COLORS else "weight" if op in WEIGHTS else "align"
    return {"op": "style", "target": target, "style": {key: op}}
