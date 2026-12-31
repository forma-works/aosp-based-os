"""Use the panel's own identifiers at authoring time only."""
import re

IDENTIFIER = re.compile("[A-Za-z]{1,32}")


def identifiers(data):
    labels, buttons = list(data["readouts"].values()), data["buttons"]
    for names in (labels, buttons):
        if (len(set(names)) != len(names)
                or not all(IDENTIFIER.fullmatch(n) for n in names)):
            raise ValueError("need distinct ASCII identifiers in each group")
    return labels, buttons


def lower(data, raw):
    """Check all button prefixes and lower named operands before normal parsing."""
    labels, buttons = identifiers(data)
    if not isinstance(raw, list) or len(raw) not in (0, len(buttons)):
        raise ValueError("expected one rule per button or []")
    slots = dict(zip(labels, "xyz"))

    def replace(token):
        if token.group() not in slots:
            raise ValueError("unknown readout")
        return slots[token.group()]

    result = []
    for button, item in zip(buttons, raw):
        if not isinstance(item, str) or not item.startswith(button + ":"):
            raise ValueError("wrong button")
        result.append(re.sub("[A-Za-z]+", replace, item[len(button) + 1:]))
    return result
