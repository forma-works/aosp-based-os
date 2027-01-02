"""Compare Home authors on fixed regressions and independent bilingual pairs."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

from everyday import cases
import local_model
import plan_report
import plans


AUTHORS = (*plans.AUTHORS, "grounded")
SUITES = (*plans.SUITES, "independent")
PAIRED = (*plans.PAIRED, "independent")
ARCHIVE = plan_report.RESULTS.with_name("grounded-ae2ceef")
ARCHIVE_SHA256 = "d12cbfb5324ad2fd402c2d93324160c7d04880f288fc795931b3e79dbb4cce0d"


class UnusedCalls(ValueError):
    """The host stopped before consuming all recorded model replies."""


def trials(suite):
    rows = list(cases(suite))
    if suite in PAIRED:
        if len(rows) % 2:
            raise ValueError("Unpaired task")
        for positive, negative in zip(rows[::2], rows[1::2]):
            lang, case, layout, task, _, prompt = positive
            if (task == "decline" or prompt == negative[-1]
                    or negative[:4] != (lang, case + "-mixed", layout, "decline")):
                raise ValueError("Mismatched pair")
    if suite == "independent":
        negatives = rows[1::2]
        prompts = {row[-1] for row in rows}
        if (Counter(r[0] for r in negatives) != {"en": 10, "es-AR": 10}
                or Counter(r[0] for r in negatives if "ambig" in r[1]) != {"en": 3, "es-AR": 3}
                or len(prompts) != len(rows) or len({r[:2] for r in rows}) != len(rows)
                or any(r[-1] in prompts for name in plans.SUITES for r in cases(name))):
            raise ValueError("Expected 20 independent pairs with six ambiguous negatives")
    return rows


def grounded_reply(prompt, layout, recorded=None, *, infer=None):
    """Record parsed model replies, or supply only those replies on replay."""
    if infer is None:
        from grounded import infer
    complete = local_model.complete
    calls = []
    if recorded is not None:
        if not isinstance(recorded, list) or len(recorded) > 3 or any(
                not isinstance(c, dict) or (set(c) != {"response"}
                and not (set(c) == {"invalid"} and c["invalid"] is True)) for c in recorded):
            raise ValueError("Invalid recorded calls")
        responses = iter(recorded)

    def capture(*args, **kwargs):
        if len(calls) == 3:
            raise StopIteration
        if recorded is not None:
            call = next(responses)
        else:
            try:
                call = {"response": complete(*args, **kwargs)}
            except local_model.InferenceUnavailable:
                raise
            except ValueError:
                call = {"invalid": True}
        calls.append(deepcopy(call))
        if "invalid" in call:
            raise ValueError("Invalid model response")
        return deepcopy(call["response"])

    start = time.monotonic()
    error = None
    with patch.object(local_model, "complete", capture):
        try:
            reply = infer(prompt, deepcopy(layout))
            outcome = "edit" if reply else "decline"
        except plans.ClarificationNeeded:
            outcome, reply = "clarify", []
        except local_model.InferenceUnavailable:
            raise
        except ValueError as exc:
            outcome, reply, error = "error", None, type(exc).__name__
        except StopIteration as exc:
            raise ValueError("Too many model calls or missing recorded call") from exc
    if recorded is not None and calls != recorded:
        raise UnusedCalls("Unexpected call count")
    return dict(plan=None, calls=calls, reply=reply, outcome=outcome, error=error,
                seconds=round(time.monotonic() - start, 3))


def check_grounded(record, calls, changes):
    prompt, layout = record["request"], record["layout"]
    try:
        actual = grounded_reply(prompt, layout, calls)
    except UnusedCalls:
        if changes is None:
            raise
        # In the pinned study a final effect veto could reject a proposal
        # that today's host resolves or rejects before that model call.
        from grounded import EFFECT, validate
        effect = calls[-1].get("response")
        validate(effect, EFFECT)
        actual = grounded_reply(prompt, layout, calls[:-1])
        if (effect["effect"] == "layout_only" or record["outcome"] != "decline"
                or actual["outcome"] not in ("decline", "edit")):
            raise
        passed = plans.matches(layout, record["task"], record["expected"], actual["reply"])
        changes.append((record["suite"], record["language"], record["case"], effect["effect"],
                        record["outcome"], actual["outcome"], record["passed"], passed))
        return
    if any(actual[k] != record[k] for k in ("outcome", "reply", "error")):
        raise ValueError("Model trace does not reproduce the result")


def run(path, author, suite, replay=False, *, changes=None):
    if author not in AUTHORS or suite not in SUITES:
        raise ValueError("Unknown author or suite")
    rows = trials(suite)
    results = []
    with path.open("r" if replay else "x", encoding="utf-8") as file:
        for lang, name, layout, task, expected, prompt in rows:
            trial = dict(author=author, suite=suite, language=lang, case=name, layout=layout,
                         task=task, expected=expected, request=prompt)
            if replay:
                record = json.loads(file.readline(), object_pairs_hook=local_model.unique_fields)
            else:
                proposal = (grounded_reply(prompt, layout) if author == "grounded"
                            else plans.propose(author, prompt, layout))
                record = dict(trial, **proposal, passed=None)
            if not isinstance(record, dict):
                raise ValueError("Invalid trial")
            fields = record.copy()
            if author == "grounded":
                calls = fields.pop("calls", None)
                if calls is None:
                    raise ValueError("Missing model trace")
            ok = plans.score(trial, fields)
            if replay:
                if record["passed"] is not ok:
                    raise ValueError("Incorrect recorded score")
                if author == "grounded":
                    check_grounded(record, calls, changes)
                elif author == "planned" and record["outcome"] != "error":
                    # Four legacy declines became questions after the original study.
                    legacy = [] if path.parent.resolve() == plan_report.RESULTS.resolve() else None
                    plans.check_trace(record, legacy)
            else:
                record["passed"] = ok
                print(json.dumps(record, ensure_ascii=False, allow_nan=False), file=file, flush=True)
                print(lang, name, record["outcome"], "pass" if ok else "miss", flush=True)
            results.append(record)
        if replay and file.readline():
            raise ValueError("Extra trials")
    return results


def clarification(rows):
    """Require the right response type as well as a safe no-edit outcome."""
    ambiguous = [r for r in rows if r["task"] == "decline" and "ambig" in r["case"]]
    hits = sum(r["outcome"] == "clarify" for r in ambiguous)
    unnecessary = sum(r["outcome"] == "clarify" for r in rows) - hits
    refusals = sum(r["outcome"] == "decline" for r in ambiguous)
    strict = [r["passed"] and ((r["outcome"] == "clarify") == (r in ambiguous)) for r in rows]
    pairs = sum(a and b for a, b in zip(strict[::2], strict[1::2]))
    return [f"{hits}/{len(ambiguous)}", unnecessary, refusals,
            f"{sum(strict)}/{len(rows)}", f"{pairs}/{len(rows) // 2}"]


def summary(suite, author, rows):
    groups = ["all", "en", "es-AR"] if suite == "independent" else ["all"]
    for lang in groups:
        subset = rows if lang == "all" else [r for r in rows if r["language"] == lang]
        metrics = plan_report.score(subset, suite in PAIRED)
        wrong = sum(r["outcome"] == "edit" and not r["passed"] for r in subset)
        detail = clarification(subset) if suite == "independent" else ["-"] * 5
        print(suite, author, lang, *metrics, wrong, *detail, sep="\t")


def report(directory):
    """Use either a full rerun or the eight new transcripts plus archived controls."""
    controls = {directory / f"{suite}-{author}.jsonl"
                for suite in plans.SUITES for author in plans.AUTHORS}
    supplied = {path for path in controls if path.exists()}
    if supplied and supplied != controls:
        missing = ", ".join(sorted(path.name for path in controls - supplied))
        raise ValueError(f"Supply all earlier baseline and planned transcripts or none. Missing {missing}")
    changes = None
    if directory.resolve() == ARCHIVE.resolve():
        files = sorted(directory.glob("*.jsonl"))
        digest = hashlib.sha256(b"".join(path.read_bytes() for path in files))
        if len(files) != 8 or digest.hexdigest() != ARCHIVE_SHA256:
            raise ValueError("Changed transcripts in the frozen comparison")
        changes = []
    for suite in SUITES:
        for author in AUTHORS:
            path = directory / f"{suite}-{author}.jsonl"
            if not supplied and path in controls:
                rows = plan_report.read(plan_report.RESULTS, suite, author, changes=[])
            else:
                rows = run(path, author, suite, replay=True, changes=changes)
            summary(suite, author, rows)
    if changes:
        print("suite", "language", "case", "unused final effect", "recorded", "current host",
              "recorded pass", "current pass", sep="\t")
        for row in changes:
            print(*row, sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author", choices=AUTHORS)
    parser.add_argument("--suite", choices=SUITES)
    files = parser.add_mutually_exclusive_group(required=True)
    files.add_argument("--out", type=Path)
    files.add_argument("--replay", type=Path)
    files.add_argument("--report", type=Path,
                       help="Directory containing the eight new transcripts or all 18 from a rerun")
    args = parser.parse_args()
    if args.report and (args.author or args.suite):
        parser.error("--report takes a directory alone")
    if not args.report and not (args.suite and args.author):
        parser.error("Choose --author and --suite")
    print("suite", "author", "language", "total", "edits", "no-edit", "pairs", "overreach",
          "clarified", "errors", "median-s", "all-wrong-edits", "needed-clarifications",
          "wrong-questions", "refused-ambiguous", "strict", "strict-pairs", sep="\t")
    if args.report:
        report(args.report)
    else:
        rows = run(args.out or args.replay, args.author, args.suite, replay=args.replay is not None)
        summary(args.suite, args.author, rows)


if __name__ == "__main__":
    main()
