"""Run python -m diagnostics.busy from the kit root.

This isolates the active-turn transcript filter for display requests that reach
the generic ("unknown") classifier branch. The booleans model window state
directly. Audio, timers, unrelated commands and downstream dispatch are omitted.
Accepted means the filter passes a phrase on for handling.
"""
import re
import sys

from monday.router import (
    _CONTROL_REQUEST, _FOLLOWUP_LEAD, _MENTIONED_WAKE, close_out_command,
    detect_wake, normalize, result_navigation, visual_followup,
)

# Display and conversational request patterns from Monday's router.
_EDIT_VERB = (r"make|change|update|show|add|remove|replace|use|keep|move|switch|set|"
              r"adjust|rewrite|rename|include|highlight|explain|redo|try|compare|summarize|"
              r"expand on|read")
_TASK_EDIT = re.compile(
    rf"^{_FOLLOWUP_LEAD}{_CONTROL_REQUEST}(?:"
    rf"(?:{_EDIT_VERB}) (?:it|that|this|those|the (?:(?:previous|last|latest) )?"
    rf"(?:clock|answer|page|card|title|layout|color|colour|background|numbers?|results?|response|text|data|chart)"
    rf"|(?:a|another) (?:title|heading|column|example))\b.*|"
    rf"(?:{_EDIT_VERB}) .+ (?:instead|on (?:that|this) (?:card|page|screen)))$"
)
_QUESTION = re.compile(
    r"^(?:(?:and|so|then|but|okay|also|wait|of those|out of those|between them|from that) )*"
    r"(?:who|whose|which|what|where|when|why|how)\b"
)
_DIRECT_REQUEST = re.compile(rf"^{_FOLLOWUP_LEAD}(?:can|could|would|will) you \S")


_FOLLOWUP_REQUEST = re.compile(
    rf"^(?:{_EDIT_VERB}|give|tell|turn|continue|go on|more|less|shorter|longer|another|simplify|"
    r"focus|rework|put|break down|sort|rank|rephrase|reformat|rearrange|help|list|display|draw|"
    r"i (?:want|need) you to|let[ ]?s|could we|is it|are you|did we|how about|"
    r"organize|translate|enlarge|shrink|zoom|undo|what about|can i|could i|is that|"
    r"does that|did you|do we|are there|can we|would that|tell me more)\b"
)


def working_followup(utterance: str, *, conversation_open=False, listen_window=False) -> bool:
    """Reduced display branch of router.working_followup for generic requests."""
    command = normalize(utterance)
    if close_out_command(utterance) or detect_wake(utterance)[0]:
        return True
    if _MENTIONED_WAKE.search(command):
        return False
    if listen_window and command:
        return True
    if result_navigation(command) or visual_followup(command) or _TASK_EDIT.fullmatch(command):
        return True
    if conversation_open:
        request = re.sub(rf"^{_FOLLOWUP_LEAD}", "", command)
        if _QUESTION.match(command) or _DIRECT_REQUEST.match(command) or _FOLLOWUP_REQUEST.match(request):
            return True
    return False


if __name__ == "__main__":
    samples = sys.argv[1:] or [
        "Visualize it", "Make the title blue", "Undo that",
        "Hey Monday, undo that", "What does the blue bar mean?",
        "The blue bar looks nice",
    ]
    print(f"{'Open':<11}{'Expired':<11}Synthetic transcript")
    for sample in samples:
        results = ["accepted" if working_followup(sample, conversation_open=state) else "ignored"
                   for state in (True, False)]
        print(f"{results[0]:<11}{results[1]:<11}{sample}")
