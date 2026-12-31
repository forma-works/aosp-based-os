"""Recompute the panel study from the captured requests. No inference."""
import argparse
from collections import Counter
import contextlib
import csv
from functools import lru_cache
import io
import sys

from evaluate import ROOT, cases, evaluate
from rules import mismatch, parse

RUNS = (
    ("controls", "controls", False, False),
    ("blind", "blind", False, False),
    ("fresh", "base", False, False),
    ("fresh", "syntax", True, False),
    ("replica", "slots", True, False),
    ("replica", "named", True, True),
)


@lru_cache(maxsize=None)
def needs_condition(width, gold):
    """Would removing a guard change a transition despite atomic bounds?"""
    for rule in parse(list(gold), width, len(gold)):
        if rule[0] and mismatch(width, [rule], [[0, 0, 0] + rule[3:]]):
            return True
    return False


def report(output, cli=None):
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    writer.writerow(["suite", "run", "task", "requires", "en", "en_reversed",
                     "es", "es_reversed", "all_pass"])
    for suite, name, grammar, named in RUNS:
        rows = cases(suite)
        with contextlib.redirect_stdout(io.StringIO()):
            outcomes = evaluate(rows, ROOT / (name + ".jsonl"), cli, grammar, named)
        counts = Counter()
        for row in rows:
            results = outcomes[row["id"]]
            if not row["gold"]:
                kind = "refusal"
            elif needs_condition(len(row["labels"]), tuple(row["gold"])):
                kind = "condition"
            else:
                kind = "writes"
            counts.update(results)
            complete = all(status == "pass" for status in results)
            if len(results) == 2:
                results = [results[0], "-", results[1], "-"]
            writer.writerow([suite, name, row["id"], kind, *results, int(complete)])
        print(name, dict(counts), file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--luau", help="path to pinned Luau CLI")
    parser.add_argument("--check", action="store_true", help="compare with scores.tsv")
    args = parser.parse_args()
    output = io.StringIO()
    report(output, args.luau)
    if args.check:
        if output.getvalue() != (ROOT / "scores.tsv").read_text(encoding="utf-8"):
            raise SystemExit("recorded and computed panel scores differ")
    else:
        sys.stdout.write(output.getvalue())


if __name__ == "__main__":
    main()
