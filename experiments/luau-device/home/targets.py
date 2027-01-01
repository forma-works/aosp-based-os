"""Identify the editable counter when one other counter is explicitly protected."""
import re


BOUNDARY = re.compile(r"\s*(?:[.,;!?]+(?:\s+(?:and|but|y|pero)\b)?|\b(?:and|but|y|pero)\b)\s*")
KEEP = re.compile(
    r"(?:please\s+|por favor\s+)?(?:(leave)|(?:do not|don['’]t)\s+(?:touch|change)|"
    r"no\s+(?:me\s+)?(?:toques|cambies))\s+(.+)")


def goal_scope(prompt, base, edits, words):
    """Return the text to check for a target, or None for an unsafe proposal.

    Only narrow the text used for name matching. Other review checks still
    inspect the entire request. Never select a counter by elimination.
    """
    counters = [row for row in base[1:] if row[0] == "count"]
    keys = {row[1] for row in counters}
    if not any((op[0] in ("update", "add") and op[1] == "count") or
               (op[0] in ("remove", "first") and op[1] in keys) for op in edits):
        return prompt

    parts = BOUNDARY.split(words(prompt).strip(" .,;!?"))
    protected = [m for part in parts if (m := KEEP.fullmatch(part))]
    if not protected:
        return prompt
    if len(parts) != 2 or len(protected) != 1 or len(edits) != 1:
        return None
    op = edits[0]
    if op[:2] != ["update", "count"] or len(op) != 5:
        return None

    keep = protected[0]
    label = keep[2]
    if keep[1]:
        noun = re.fullmatch(r"(.+)\s+(?:alone|unchanged|untouched)", label)
        if not noun:
            return None
        label = noun[1]
    untouched = [row for row in counters if words(row[2]) == label]
    if len(untouched) != 1 or untouched[0][1] == op[2]:
        return None

    # Check every folded label, including collisions that an exact accented
    # match would otherwise conceal. Only the goal may change.
    change = parts[1] if parts[0] == keep[0] else parts[0]
    if re.search(r"\b(?:not|never|don['’]t|no|nunca|sin)\b", change):
        return None
    matches = [row for row in counters if re.search(
        rf"(?<!\w){re.escape(words(row[2]))}(?!\w)", change)]
    if len(matches) != 1 or matches[0][:3] != op[1:4] or matches[0][3] == op[4]:
        return None
    return change
