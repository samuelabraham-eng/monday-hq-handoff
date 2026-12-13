"""Immediate room content from the request and stable, local reference facts."""
import re

from .room_visual import _NUMBER, chart_data


_DATA_REQUEST = re.compile(
    r"^(?:(?:(?:hey|okay|ok)[, ]+)?monday\b[, :]+)?"
    r"(?:(?:(?:can|could|would) you|i (?:want|need) you to) )?(?:please )?"
    r"(?:(?:compare|graph|chart|plot|visuali[sz]e)\s+|"
    r"(?:show|make|create)(?: me)? (?:a )?(?:bar )?(?:chart|graph|plot) (?:of|for|with)\s+)",
    re.I,
)
_DATA_TOPIC = re.compile(
    r"^(?:the )?(?:(?P<heading>[^,;:]{1,85}?):\s*(?=[^\W\d_])|"
    r"(?P<measure>[^,;:]{1,85}?) for )",
    re.I,
)
_DATA_SEPARATOR = re.compile(
    r"\s*(?:(?<![0-9]),|,(?![0-9]{3}(?![0-9]))|;)\s*(?:and\s+)?|"
    r"\s+(?:and|versus|vs\.?)\s+",
    re.I,
)
_SMALL_NUMBERS = dict(zip(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen".split(), range(20)
))
_TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
_SPOKEN_VALUES = _SMALL_NUMBERS | _TENS
_SMALL_WORDS = "|".join(_SMALL_NUMBERS)
_ONE_DIGIT_WORDS = "|".join(word for word, value in _SMALL_NUMBERS.items() if 0 < value < 10)
_TENS_WORDS = "|".join(_TENS)
_NUMBER_WORDS = rf"(?:{_SMALL_WORDS}|{_TENS_WORDS}|hundred|thousand|million|billion|trillion)"
_SPOKEN_AMOUNT = (
    r"(?:(?P<spoken_sign>minus|negative|plus|positive) )?"
    rf"(?P<spoken_count>(?:{_TENS_WORDS})(?:[ -](?:{_ONE_DIGIT_WORDS}))?|{_SMALL_WORDS})(?![a-z-])"
    rf"(?: (?!{_NUMBER_WORDS}\b|(?:to|through|or|and|point|dot)\b)"
    r"(?P<spoken_unit>[a-z]+(?: [a-z]+){0,2}))?"
)
_LABELED_VALUE = re.compile(
    r"(?P<label>[^,;:=]+?)(?P<relation>\s+(?:has|had|is|was|with|at)\s+|\s*[:=]\s*|\s+)"
    rf"(?P<detail>\(?{_NUMBER.pattern}\)?|{_SPOKEN_AMOUNT})(?={_DATA_SEPARATOR.pattern}|$)",
    re.I,
)
_UNCERTAIN_VALUE = re.compile(
    r"\b(?:about|around|roughly|approximately|at least|at most|up to|more than|less than|"
    rf"over|under|nearly|between)$|(?:\d|\b{_NUMBER_WORDS}) (?:to|through|or|and|point|dot)$|[<>~≤≥]$",
    re.I,
)
_NUMBER_UNIT = re.compile(rf"{_NUMBER_WORDS}\b", re.I)


def numeric_clock_request(text):
    words = " ".join(re.findall(r"[a-z0-9]+", text.casefold()))
    words = re.sub(r"^(?:(?:hey |okay |ok )?monday )?(?:(?:i (?:want|need) you to|"
                   r"(?:can|could|would) you) )?(?:please )?", "", words)
    room = r"(?:monday hq|(?:the )?(?:monday|hq)(?: clock)?|(?:the |my )?(?:clock|time)(?: display)?)"
    digits = r"(?:a number|numbers|digits|numerals|numeric time|digital time|digital|numeric)"
    words_mode = r"(?: instead of (?:the )?(?:words|text|written time))?"
    return bool(re.fullmatch(
        rf"(?:(?:update|change|set|switch) {room} (?:so (?:that )?(?:it |the clock )?(?:shows?|displays?)|"
        rf"to(?: show| display| use)?) {digits}{words_mode}|"
        rf"(?:make|turn) {room} (?:digital|numeric){words_mode}|"
        rf"(?:show|display|write) (?:the |my )?(?:time|clock) (?:as|in|using) {digits}{words_mode}|"
        rf"(?:use|show) {digits} (?:for|on) (?:the |my )?(?:room )?clock{words_mode})",
        words))


def _card(kind, title, summary="", rows=()):
    return {"kind": kind, "title": title[:90], "summary": summary[:320],
            "rows": [{"label": label[:72], "detail": detail[:220]} for label, detail in rows[:6]]}


# These short, stable explanations do not depend on a connected account or on
# model output. Only use them for matching explanatory or comparison requests.
_TERMS = {
    "Wide shot": (r"\bwide shots?\b", "Shows the subject in its surroundings. Use it to establish where the action happens."),
    "Close-up": (r"\bclose[ -]?ups?\b", "Fills the frame with a face or detail. Use it to direct attention to a reaction or movement."),
    "Medium shot": (r"\bmedium shots?\b", "Shows both expression and body language, often by framing a person from the waist up."),
    "Aperture": (r"\baperture\b", "The lens opening controls how much light enters. A wider opening can give a shallower depth of field."),
    "Shutter speed": (r"\bshutter speed\b", "Exposure time controls how motion appears. A shorter exposure freezes more movement."),
    "White balance": (r"\bwhite balance\b", "Sets the camera’s color reference so a neutral surface looks neutral under the scene’s lighting."),
    "RAW": (r"\braw(?= (?:photos?|images?|files?|format|footage|video)\b)|\braw\b(?=.*\bjpe?g\b)|(?<=jpeg and )raw\b", "Retains sensor data for greater latitude when adjusting exposure and color during editing."),
    "JPEG": (r"\bjpe?g\b", "Stores a processed, compressed image that is ready to view or share."),
}


def _subject(text):
    return text.strip(" .!?,'\"")[:120]


def _data_detail(item):
    words = item["spoken_count"]
    if words is None:
        unit = item["unit"] or ""
        return None if _NUMBER_UNIT.match(unit) else item["detail"].strip()
    if not item["relation"].strip() and not words.islower():
        return None
    count = sum(_SPOKEN_VALUES[word] for word in re.split("[ -]", words.casefold()))
    sign = (item["spoken_sign"] or "").casefold()
    prefix = "-" if sign in ("minus", "negative") else "+" if sign else ""
    unit = item["spoken_unit"] or ""
    return f"{prefix}{count} {unit}".rstrip()


def _data_view(text):
    request = _DATA_REQUEST.match(text)
    if request is None:
        return None
    data = re.sub(r"(?:,? please)?[.!?]*$", "", text[request.end():], flags=re.I)
    topic = _DATA_TOPIC.match(data)
    title = (topic["heading"] or topic["measure"]).strip() if topic else "Comparison"
    if topic:
        data = data[topic.end():]
    rows, offset = [], 0
    while offset < len(data):
        item = _LABELED_VALUE.match(data, offset)
        if item is None or len(rows) == 6:
            return None
        label, detail = item["label"].strip(), _data_detail(item)
        if detail is None or len(label) > 72 or len(detail) > 220 or _UNCERTAIN_VALUE.search(label):
            return None
        rows.append((label, detail))
        separator = _DATA_SEPARATOR.match(data, item.end())
        offset = separator.end() if separator else item.end()
    card = _card("comparison", title[:1].upper() + title[1:], rows=rows)
    return card if chart_data(card) else None


def first_view(question, command=None):
    """Show local facts or the scope of the current request."""
    if command:
        if command.kind in ("use_app", "use_mcp", "use_skill"):
            return _card("outline", command.name, rows=[("Request", command.prompt or question)])
        return None
    text = " ".join(question.split())
    low = text.casefold()
    if not text:
        return None
    if data := _data_view(text):
        return data
    if re.search(r"\b(compare|comparing|difference|explain|explaining|what is|what are|vs|versus|illustrate)\b", low):
        if not re.search(r"\b(my(?! (?:first |next |upcoming )?(?:film|video|shoot)\b)|our|search|latest|recent|current|"
                         r"look up|files?|prices?|inbox|calendar|account|settings?|research|according to)\b", low):
            concepts = [(match.start(), label, detail) for label, (pattern, detail) in _TERMS.items()
                        if (match := re.search(pattern, low))]
            if concepts:
                rows = [(label, detail) for _, label, detail in sorted(concepts)]
                if len(rows) == 1:
                    return _card("answer", rows[0][0], rows[0][1])
                return _card("comparison", " and ".join(label for label, _ in rows[:2]), rows=rows)
    if not re.search(r"\b(?:already|did|have i|according to|from|my list|my gear|my notes)\b", low) and re.search(
            r"\b(checklist|pack|prepare|prep)\b", low) and re.search(
            r"\b(video shoot|photo shoot|camera kit|film shoot|shoot day)\b", low):
        return _card("checklist", "Shoot preparation", rows=[
            ("Power", "Charge the camera batteries and pack a spare."),
            ("Media", "Check available space and confirm earlier footage is backed up."),
            ("Test clip", "Record and play back a short clip to check picture and sound.")])
    explicit = re.search(r"\b(?:checklist|to-do list|todo list)\s+(?:of|with|including|containing)\s+(.+)", text, re.I)
    if explicit:
        items = [_subject(s) for s in re.split(r",|\s+and\s+", explicit[1], flags=re.I) if _subject(s)]
        if len(items) >= 2:
            return _card("checklist", "Checklist", rows=[(item, "") for item in items[:6]])
    change = re.fullmatch(r"(?:please )?(?:update|change|adjust|modify) (.{2,90}?) (?:so that|so|to make) (.{2,190})[.!?]?", text, re.I)
    if change:
        return _card("outline", _subject(change[1]), rows=[("Requested behavior", _subject(change[2]))])
    comparison = re.search(r"\b(?:compar(?:e|ing)|difference between) (.+?) (?:and|vs\.?|versus|with) (.+)", text, re.I)
    if comparison:
        return _card("comparison", "Comparison requested",
                     rows=[(_subject(value), "") for value in comparison.groups()])
    return _card("outline", "Your request", text)
