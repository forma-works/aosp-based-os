"""Rescore local Home trials and identify improvements and regressions offline."""
import argparse
from collections import Counter
import json
from pathlib import Path

from home.evaluate import cases, DECLINE, passes


def load(path, allow_prefix=False, *, paired=False):
    prompts = list(cases(paired))
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if not (0 < len(records) <= len(prompts)) or (len(records) < len(prompts) and not allow_prefix):
        raise ValueError(f"{path} has {len(records)} trials, expected {len(prompts)}")
    for number, (row, expected) in enumerate(zip(records, prompts), 1):
        if (row["intent"], row["language"], row["request"]) != expected:
            raise ValueError(f"{path} row {number} is for a different prompt")
        ok = row["error"] is None and passes(*expected[:2], row["reply"])
        if row["passed"] is not ok:
            raise ValueError(f"{path} row {number} disagrees with the current scorer")
    return records


def replay_review(records):
    """Apply the current proposal filter to recorded replies without rerunning inference."""
    from home.evaluate import layout
    from local_model import review

    for row in records:
        if row["error"] is not None:
            # Never turn invalid model output into a successful decline.
            yield row
            continue
        kind, lang = row["intent"], row["language"]
        reply = review(row["request"], layout(kind, lang), row["reply"])
        yield dict(row, reply=reply, passed=passes(kind, lang, reply))


def buckets(row):
    intent = row["intent"]
    yield "all"
    yield row["language"]
    yield "decline" if intent in DECLINE else "create" if intent.startswith("new-") else "edit"


def pair_scores(records):
    # Each supported request is followed by its no-edit contrast in the
    # same language. An interrupted prefix may end with an unmatched edit.
    pending = {}
    for row in records:
        lang = row["language"]
        if row["intent"] in DECLINE:
            yield pending.pop(lang) and row["passed"]
        else:
            pending[lang] = row["passed"]


def compare(before, after, *, paired=False):
    # load() verifies prompt identity in order. Never compare a partial run to
    # a full run using two different denominators.
    totals, original, current = Counter(), Counter(), Counter()
    changes = []
    for index, (old, new) in enumerate(zip(before, after), 1):
        for group in buckets(new):
            totals[group] += 1
            original[group] += old["passed"]
            current[group] += new["passed"]
        if old["passed"] != new["passed"]:
            changes.append((index, "gain" if new["passed"] else "loss", new))
    for group in ("all", "en", "es-AR", "create", "edit", "decline"):
        if totals[group]:
            print(f"{group:8} {original[group]} -> {current[group]} of {totals[group]}")
    if paired:
        old_pairs = list(pair_scores(before))
        new_pairs = list(pair_scores(after[:len(before)]))
        print(f"Both correct: {sum(old_pairs)} -> {sum(new_pairs)} of {len(old_pairs)} pairs")
    for index, direction, row in changes:
        print(f'{direction} #{index} {row["language"]} {row["intent"]} {row["request"]}')
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--review", action="store_true",
                        help="Replay the current local review on one set of recorded replies")
    parser.add_argument("--partial-baseline", action="store_true",
                        help="Allow an interrupted baseline and compare only its completed prefix")
    parser.add_argument("--pairs", action="store_true",
                        help="Use the separate 24-request paired suite instead of the original 100")
    args = parser.parse_args()
    if args.review == (args.candidate is not None):
        parser.error("Specify either a candidate file or --review")
    before = load(args.baseline, args.partial_baseline, paired=args.pairs)
    after = list(replay_review(before)) if args.review else load(args.candidate, paired=args.pairs)
    compare(before, after, paired=args.pairs)
