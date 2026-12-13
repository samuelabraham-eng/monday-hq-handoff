"""Offline subset of the wake, navigation and display routing grammar."""


from __future__ import annotations

import re
import unicodedata


_ROOM_NAME = r"(?:monday|mundy|munday|mondy)"
_LEAD_WORD = r"(?:um+|uh+|oh|okay|ok|alright|all right|well|so|please|actually|yo)"
_CONTROL_LEAD = rf"(?:{_LEAD_WORD} )*"
_SPOKEN_SPACE = r"[\W_]+"
_WAKE_PREFIX = re.compile(
    rf"^(?:{_LEAD_WORD}{_SPOKEN_SPACE})*(?:(?P<greeting>hey|a){_SPOKEN_SPACE})?"
    rf"{_ROOM_NAME}\b(?!['’][a-z])",
    re.IGNORECASE,
)
_WAKE_SEPARATOR = re.compile(r"^[\s,.!?:-]*")
_MENTIONED_WAKE = re.compile(rf"\bhey {_ROOM_NAME}\b")
_BARE_WAKE_REQUEST = re.compile(
    rf"^{_CONTROL_LEAD}(?:who(?:s|d)?|whose|which|what(?:s|d)?|where(?:s|d)?|"
    r"when(?:s|d)?|why(?:s|d)?|how(?:s|d)?|"
    r"(?:am i|are you|is it|is school|do you|does it|did you|should i|"
    r"(?:can|could|would|will) you)|i (?:want|need) you to|lets|let us|"
    r"add|adjust|build|cancel|change|check|close|compare|connections|create|"
    r"disable|display|do|draw|enable|explain|find|get|give|go|graph|"
    r"help|list|look|make|mute|next|open|play|plot|previous|read|recall|"
    r"reload|remove|repeat|reply|research|restart|resume|save|send|set|"
    r"show|start|status|stop|summarize|switch|tell|text|turn|uncheck|"
    r"unmute|update|use|visuali[sz]e|weather|write)\b"
)


def normalize(text: str) -> str:
    """Lowercase, drop apostrophes, punctuation -> space, collapse whitespace."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    text = text.replace("’", "'").replace("‘", "'")
    text = re.sub(r"['`]", "", text)          # don't -> dont, monday's -> mondays
    text = re.sub(r"[^a-z0-9]+", " ", text)   # to-do -> to do
    return re.sub(r"\s+", " ", text).strip()


def detect_wake(text: str) -> tuple[bool, str]:
    """Return whether speech begins with a direct room address and its command."""
    command = _wake_command(text)
    return (False, "") if command is None else (True, normalize(command))


def _wake_command(text: str) -> str | None:
    """Strip a leading address and immediate repeats, preserving the request."""
    remaining = (text or "").strip()
    accepted = False
    while match := _WAKE_PREFIX.match(remaining):
        greeting = (match["greeting"] or "").lower()
        remainder = _WAKE_SEPARATOR.sub("", remaining[match.end():], count=1).strip()
        words = normalize(remainder)
        repeats = _WAKE_PREFIX.match(remainder)
        # A clipped "Hey" can sound like "a". Require another address or an
        # empty utterance. A bare "Monday" before a sentence needs a request.
        if words and greeting != "hey" and not repeats and (
            greeting == "a" or not _BARE_WAKE_REQUEST.match(words)
        ):
            break
        accepted, remaining = True, remainder
    return remaining if accepted else None


DISMISS_RE = re.compile(
    r"^(?:never ?mind|nvm|forget it|forget that|cancel|cancel that|stop"
    r"|nothing|no thanks|nothing thanks|scratch that|as you were"
    r"|that s all|that s it|we re done|were done|done for now|go to sleep"
    r"|stand down|dismissed|goodnight monday|good night monday)$"
)

# Close out also works after the follow-up window expires.
# The stop and restart controls have their own active-task scope below.
_CONTROL_REQUEST = r"(?:(?:can|could|would|will) you (?:please )?|(?:i (?:want|need) you to|lets|let us) )?"
_CONTROL_TAIL = r"(?: (?:please|for me|thanks|thank you))?"
# Silero and Parakeet can deliver "Closeout Monday" as a single command.
# Match the whole sign-off before deciding whether Monday begins a new turn.
_CLOSE_OUT = re.compile(
    rf"{_CONTROL_LEAD}{_CONTROL_REQUEST}(?:just )?"
    rf"(?P<command>(?:close|closed|clothes|cloze) (?:it |this |us )?out|closeout)"
    rf"{_CONTROL_TAIL}(?: {_ROOM_NAME}{_CONTROL_TAIL})?"
)


_RESULT_NAVIGATION = re.compile(
    rf"{_CONTROL_LEAD}{_CONTROL_REQUEST}(?:(?:show|show me|go to|open) )?(?:the )?"
    rf"(?:previous|next) (?:result|visual|answer|artifact){_CONTROL_TAIL}"
)


_FOLLOWUP_LEAD = r"(?:(?:actually|also|please|instead|wait|and|then|okay|now) )*"
_VISUAL_SUBJECT = (
    r"(?:it|this|that|(?:those|these)(?: (?:results|numbers))?|"
    r"(?:the |your |my )?(?:(?:last|prior|previous|latest) )?"
    r"(?:answers?|results?|responses?|data|numbers|findings|(?:skill )?list|comparison|card))"
)
_VISUAL_FORMAT = (
    r"(?:a |an |the )?(?:(?:bar|line|pie|scatter) )?"
    r"(?:visual|chart|graph|plot|diagram|visuali[sz]ation|map|table)"
)
_TASK_VISUAL = re.compile(
    rf"{_FOLLOWUP_LEAD}{_CONTROL_REQUEST}(?:"
    rf"visuali[sz]e(?: {_VISUAL_SUBJECT})?(?: (?:in|as|with) {_VISUAL_FORMAT})?"
    rf"|(?:chart|graph|plot) {_VISUAL_SUBJECT}"
    rf"|(?:show|make|draw|create|build|display)(?: me)? (?:"
    rf"{_VISUAL_SUBJECT} (?:as |in |with )?{_VISUAL_FORMAT}"
    rf"|{_VISUAL_FORMAT}(?: (?:of|for|from) {_VISUAL_SUBJECT})?)"
    rf"|(?:put|turn) {_VISUAL_SUBJECT} (?:in|as|into|on|with) {_VISUAL_FORMAT})"
    r"(?: (?:here|on (?:the |my )?(?:tv|screen)))?"
    rf"{_CONTROL_TAIL}"
)
_SPECIFIC_VISUAL = re.compile(r"\b(?:(?:line|pie|scatter) (?:chart|graph|plot)|map|table)\b")


def close_out_command(utterance: str) -> str | None:
    """Recognize the entire sign-off, with an optional room address."""
    match = _CLOSE_OUT.fullmatch(normalize(directed_text(utterance)))
    return match["command"] if match else None


def result_navigation(utterance: str) -> bool:
    return bool(_RESULT_NAVIGATION.fullmatch(normalize(directed_text(utterance))))


def visual_followup(command: str, *, allow_specific_format: bool = True) -> bool:
    """Recognize visual requests referring to the current result."""
    simple = normalize(directed_text(command))
    return bool(_TASK_VISUAL.fullmatch(simple) and (
        allow_specific_format or not _SPECIFIC_VISUAL.search(simple)
    ))


def directed_text(utterance: str) -> str:
    """Preserve dictation punctuation and case after all leading wake addresses."""
    command = _wake_command(utterance)
    return utterance.strip() if command is None else command
