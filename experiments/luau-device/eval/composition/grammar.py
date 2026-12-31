"""Generate a llama.cpp grammar from the available interface."""
from itertools import combinations
import json


def grammar(width, count, interface=None):
    if any(type(n) is not int or not 1 <= n <= 3 for n in (width, count)):
        raise ValueError("invalid interface size")
    names = "xyz"[:width]
    # The empty list must stay possible even when exactly one rule is requested.
    sequence = ' "," '.join(["rule"] * count)
    variables = '[' + names + ']'
    symbols = dict(zip(names, names))
    if interface:
        labels, buttons = interface
        symbols = dict(zip(names, labels))
        variables = " | ".join(map(json.dumps, labels))
        sequence = ' "," '.join(json.dumps('"' + b + ':') + ' body ' + json.dumps('"')
                                for b in buttons)
    lines = [
        'root ::= ' + json.dumps('{"rules":[') + ' (' + sequence + ')? "]}"',
        'rule ::= ' + json.dumps('"') + ' guard? writes-' + names + ' ' + json.dumps('"'),
        'guard ::= var ("<" | ">" | "=" | "<=" | ">=") value ":"',
        'var ::= ' + variables,
        'value ::= var | "0" | "-"? [1-9] [0-9]?',
        'op ::= "=" | "+=" | "-="',
    ]
    if interface:
        lines[1] = 'body ::= guard? writes-' + names
    # A production for each subset of still available destinations prevents
    # duplicate writes while allowing all orderings and partial updates.
    for size in range(1, width + 1):
        for subset in combinations(names, size):
            available = "".join(subset)
            options = []
            for name in available:
                rest = available.replace(name, "")
                tail = ' ("," writes-' + rest + ')?' if rest else ""
                options.append(json.dumps(symbols[name]) + " op value" + tail)
            lines.append("writes-" + available + " ::= " + " | ".join(options))
    return "\n".join(lines) + "\n"
