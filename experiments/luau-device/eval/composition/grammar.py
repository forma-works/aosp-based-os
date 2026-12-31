"""Generate a llama.cpp grammar solely from the panel dimensions."""
from itertools import combinations
import json


def grammar(width, count):
    if any(type(n) is not int or not 1 <= n <= 3 for n in (width, count)):
        raise ValueError("invalid interface size")
    names = "xyz"[:width]
    # The empty list must stay possible even when exactly one rule is requested.
    sequence = ' "," '.join(["rule"] * count)
    lines = [
        'root ::= ' + json.dumps('{"rules":[') + ' (' + sequence + ')? "]}"',
        'rule ::= ' + json.dumps('"') + ' guard? writes-' + names + ' ' + json.dumps('"'),
        'guard ::= var ("<" | ">" | "=" | "<=" | ">=") value ":"',
        'var ::= [' + names + ']',
        'value ::= var | "0" | "-"? [1-9] [0-9]?',
        'op ::= "=" | "+=" | "-="',
    ]
    # A production for each subset of still available destinations prevents
    # duplicate writes while allowing all orderings and partial updates.
    for size in range(1, width + 1):
        for subset in combinations(names, size):
            available = "".join(subset)
            options = []
            for name in available:
                rest = available.replace(name, "")
                tail = ' ("," writes-' + rest + ')?' if rest else ""
                options.append(json.dumps(name) + " op value" + tail)
            lines.append("writes-" + available + " ::= " + " | ".join(options))
    return "\n".join(lines) + "\n"
