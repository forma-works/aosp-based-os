"""Parse button rules as data, then compare their state transitions."""
from itertools import product
import operator
from pathlib import Path
import re
import subprocess
import tempfile


OPERAND = r"([xyz]|0|-?[1-9][0-9]?)"
GUARD = re.compile(r"([xyz])(<=|>=|[<>=])" + OPERAND)
WRITE = re.compile(r"([xyz])(=|\+=|-=)" + OPERAND)
COMPARISONS = (operator.lt, operator.gt, operator.eq, operator.le, operator.ge)


def parse(raw, width, count):
    """Encode a guard triple followed by one triple per simultaneous write."""
    if any(type(n) is not int or not 1 <= n <= 3 for n in (width, count)):
        raise ValueError("invalid interface size")
    if not isinstance(raw, list) or len(raw) not in (0, count):
        raise ValueError("expected one rule per button or []")
    names = "xyz"[:width]

    def operand(token):
        # References -101..-103 cannot collide with literals -99..99.
        return -101 - names.index(token) if token in "xyz" else int(token)

    rules = []
    for text in raw:
        if not isinstance(text, str) or len(text) > 27:
            raise ValueError("invalid rule")
        guard, colon, writes = text.rpartition(":")
        rule = [0, 0, 0]
        if colon:
            match = GUARD.fullmatch(guard)
            if not match:
                raise ValueError("invalid guard")
            left, cmp, right = match.groups()
            rule = [names.index(left) + 1, ("<", ">", "=", "<=", ">=").index(cmp) + 1,
                    operand(right)]
        for write in writes.split(","):
            match = WRITE.fullmatch(write)
            if not match:
                raise ValueError("invalid write")
            dest, op, rhs = match.groups()
            index = names.index(dest) + 1
            if index in rule[3::3]:
                raise ValueError("duplicate destination")
            rule.extend((index, ("=", "+=", "-=").index(op) + 1, operand(rhs)))
        rules.append(rule)
    return rules


def tap(state, rule):
    """Evaluate one parsed button against an immutable tuple."""
    def read(value):
        return state[-101 - value] if value < -100 else value

    left, cmp, right = rule[:3]
    if left and not COMPARISONS[cmp - 1](state[left - 1], read(right)):
        return state
    result = list(state)
    for i in range(3, len(rule), 3):
        dest, op, rhs = rule[i:i + 3]
        old, value = state[dest - 1], read(rhs)
        result[dest - 1] = (value, old + value, old - value)[op - 1]
    return tuple(result) if min(result) >= 0 and max(result) <= 99 else state


def mismatch(width, expected, actual):
    """One-step equivalence at every legal state implies equivalence for all tap sequences."""
    if not expected or len(expected) != len(actual):
        raise ValueError("need two complete nonempty programs")
    for button, (want, got) in enumerate(zip(expected, actual), 1):
        if want == got:
            continue
        for before in product(range(100), repeat=width):
            after, observed = tap(before, want), tap(before, got)
            if after != observed:
                return dict(before=list(before), button=button, expected=list(after),
                            actual=list(observed))
    return None


def check_luau(cli, states, rules):
    """Cross-check a batch using only numeric inputs and a trusted Luau interpreter."""
    def table(row):
        if not all(type(value) is int for value in row):
            raise ValueError("expected integers")
        return "{" + ",".join(map(str, row)) + "}"

    if not states or not rules:
        raise ValueError("empty replay")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "run.luau"
        with path.open("w", encoding="utf-8") as script:
            for name, rows in (("states", states), ("rules", rules)):
                script.write("local " + name + " = {" + ",".join(map(table, rows)) + "}\n")
            script.write(Path(__file__).with_name("replay.luau").read_text(encoding="utf-8"))
        output = subprocess.check_output([cli, path], text=True, timeout=30)
    expected = "".join(",".join(map(str, tap(state, rule))) + "\n"
                       for state in states for rule in rules)
    if output != expected:
        raise AssertionError("Luau and Python transitions differ")
