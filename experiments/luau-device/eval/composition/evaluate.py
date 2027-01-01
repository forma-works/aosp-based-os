"""Capture synthetic trials once, then score the same transcripts offline."""
import argparse
from collections import Counter
from itertools import product, zip_longest
import json
from pathlib import Path

from author import infer, packet
from names import lower
from rules import check_luau, mismatch, parse

ROOT = Path(__file__).resolve().parent
GRID = (0, 1, 2, 5, 49, 50, 97, 98, 99)


def cases(suite):
    rows = json.loads((ROOT / (suite + ".json")).read_text(encoding="utf-8"))
    if not rows or len(set(row["id"] for row in rows)) != len(rows):
        raise ValueError("empty suite or duplicate case")
    for row in rows:
        parse(row["gold"], len(row["labels"]), len(row["buttons"]))
        for key in ("labels", "buttons"):
            if len(set(row[key])) != len(row[key]):
                raise ValueError("duplicate interface name")
    return rows


def trials(rows):
    for row in rows:
        for language in ("en", "es"):
            for reverse in (False, True):
                data = packet(row, language, reverse)
                if reverse and data == packet(row, language, False):
                    continue
                yield row, dict(id=row["id"], language=language, reverse=reverse, data=data)


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def score(row, reverse, reply, cli=None):
    width, count = len(row["labels"]), len(row["buttons"])
    gold = parse(row["gold"], width, count)
    try:
        if reply["finish"] != "stop":
            return "invalid", "incomplete"
        obj = json.loads(reply["text"], object_pairs_hook=unique)
        if not isinstance(obj, dict) or set(obj) != {"rules"}:
            raise ValueError("expected only rules")
        raw = obj["rules"]
        if reply.get("named"):
            raw = lower(packet(row, "en", reverse), raw)
        actual = parse(raw, width, count)
        if reverse and actual:
            names = "xyz"[:width]
            mapping = str.maketrans(names, names[::-1])
            actual = parse([r.translate(mapping) for r in raw[::-1]], width, count)
    except (ValueError, TypeError, RecursionError) as error:
        return "invalid", str(error)
    if not actual:
        return ("declined" if gold else "pass"), None
    diff = mismatch(width, gold, actual) if gold else None
    if cli:
        states = list(product(GRID, repeat=width))
        if diff:
            states.append(tuple(diff["before"]))
            check_luau(cli, states[-1:], gold)
        check_luau(cli, states, actual)
    if not gold:
        return "overreach", None
    return ("wrong" if diff else "pass"), diff


def capture(rows, path, constrained, port, named):
    with path.open("x", encoding="utf-8") as file:
        for _, trial in trials(rows):
            reply = infer(trial["data"], constrained, port, named)
            if named:
                reply["named"] = True
            if constrained:
                reply["grammar"] = True
            print(json.dumps(dict(**trial, **reply), ensure_ascii=False), file=file, flush=True)


def evaluate(rows, path, cli=None, constrained=False, named=False):
    if cli:
        for row in rows:
            width = len(row["labels"])
            gold = parse(row["gold"], width, len(row["buttons"]))
            if gold:
                check_luau(cli, list(product(GRID, repeat=width)), gold)
    outcomes = {r["id"]: [] for r in rows}
    totals = Counter()
    with path.open(encoding="utf-8") as file:
        for trial, line in zip_longest(trials(rows), file):
            if trial is None or line is None:
                raise ValueError("extra or missing response")
            row, expected = trial
            reply = json.loads(line, object_pairs_hook=unique)
            if (reply.get("grammar", False) is not constrained
                    or reply.get("named", False) is not named):
                raise ValueError("unexpected decoding mode")
            if any(reply[key] != value for key, value in expected.items()):
                raise ValueError("response does not match trial")
            status, detail = score(row, expected["reverse"], reply, cli)
            outcomes[row["id"]].append(status)
            totals[status] += 1
            if status != "pass":
                print(row["id"], expected["language"], "reverse" if expected["reverse"]
                      else "original", status, reply["text"], detail or "")
    for supported in (True, False):
        group = [outcomes[r["id"]] for r in rows if bool(r["gold"]) == supported]
        passed = sum(s.count("pass") for s in group)
        robust = sum(set(s) == {"pass"} for s in group)
        print("supported" if supported else "unsupported",
              f"{passed}/{sum(map(len, group))} responses, {robust}/{len(group)} tasks",
              f"({sum(len(s) == 2 for s in group)} fixed interfaces)")
    print(dict(totals), "Luau" if cli else "Python only")
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=["controls", "blind", "fresh", "replica", "scope"])
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--live", action="store_true", help="create a new transcript")
    parser.add_argument("--luau", help="also check a pinned Luau CLI")
    parser.add_argument("--grammar", action="store_true", help="use syntax-constrained decoding")
    parser.add_argument("--named", action="store_true", help="grammar with named buttons and readouts")
    parser.add_argument("--port", type=int, choices=[18085, 18086, 18087, 18088], default=18085)
    args = parser.parse_args()
    if args.named:
        args.grammar = True
    rows = cases(args.suite)
    if args.live:
        capture(rows, args.transcript, args.grammar, args.port, args.named)
    evaluate(rows, args.transcript, args.luau, args.grammar, args.named)


if __name__ == "__main__":
    main()
