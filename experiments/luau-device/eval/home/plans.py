"""Compare direct and planned Home proposals on the same public layouts."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import time

from everyday import cases, matches
from bridge import ClarificationNeeded
import local_model


AUTHORS = ("baseline", "planned")
SUITES = ("everyday", "paraphrases", "transfer", "followup", "unseen")
PAIRED = ("followup", "unseen")


def propose(author, prompt, layout):
    """Keep the request and a copy of the public layout separate from the key."""
    plan = None

    def trace(data):
        nonlocal plan
        plan = deepcopy(data)

    start = time.monotonic()
    error = None
    try:
        if author == "planned":
            from intent import infer
            reply = infer(prompt, deepcopy(layout), trace=trace)
        else:
            reply = local_model.infer(prompt, deepcopy(layout))
        outcome = "edit" if reply else "decline"
    except ClarificationNeeded:
        outcome, reply = "clarify", []
    except local_model.InferenceUnavailable:
        raise
    except ValueError as exc:
        outcome, reply, error = "error", None, type(exc).__name__
    return dict(plan=plan, reply=reply, outcome=outcome, error=error,
                seconds=round(time.monotonic() - start, 3))


def score(trial, record):
    fields = {"plan", "reply", "outcome", "error", "seconds", "passed"}
    if (not isinstance(record, dict) or set(record) != set(trial) | fields
            or any(record[k] != v for k, v in trial.items())):
        raise ValueError("Record does not match trial")
    seconds, plan = record["seconds"], record["plan"]
    if type(seconds) not in (int, float) or seconds < 0 or not math.isfinite(seconds):
        raise ValueError("Invalid duration")
    if plan is not None and (trial["author"] != "planned" or not isinstance(plan, dict)
                             or set(plan) not in ({"plan"}, {"plan", "verification"})):
        raise ValueError("Invalid plan trace")

    outcome, error, reply = record["outcome"], record["error"], record["reply"]
    if outcome == "error":
        if not isinstance(error, str) or not error or reply is not None:
            raise ValueError("Invalid error record")
        return False
    if trial["author"] == "planned" and plan is None:
        raise ValueError("Missing plan trace")
    if trial["author"] == "baseline" and outcome == "clarify":
        raise ValueError("Unexpected baseline clarification")
    allowed = ("edit",) if reply else ("clarify", "decline")
    if (error is not None or not isinstance(reply, list) or outcome not in allowed
            or any(not isinstance(op, list) or not 2 <= len(op) <= 5
                   or not all(isinstance(s, str) for s in op) for op in reply)):
        raise ValueError("Inconsistent outcome and edits")
    if plan is not None:
        from intent import PLAN, VERDICT, validate
        validate(plan["plan"], PLAN)
        if "verification" in plan:
            validate(plan["verification"], VERDICT)
            decision = plan["verification"]["result"]
            if ((decision == "complete") != bool(reply)
                    or (decision == "incomplete" and outcome != "decline")):
                raise ValueError("Inconsistent review decision")
        elif reply:
            raise ValueError("Edit without review")
    return matches(trial["layout"], trial["task"], trial["expected"], reply)


def run(path, author, suite, replay=False):
    if author not in AUTHORS or suite not in SUITES:
        raise ValueError("Unknown author or suite")
    rows = list(cases(suite))
    if suite in PAIRED:
        if len(rows) % 2:
            raise ValueError("Unpaired task")
        for positive, negative in zip(rows[::2], rows[1::2]):
            lang, name, layout, task, _, request = positive
            if (task == "decline" or request == negative[-1]
                    or negative[:4] != (lang, name + "-mixed", layout, "decline")):
                raise ValueError("Mismatched pair")

    outcomes, totals, passed = Counter(), Counter(), Counter()
    results = []
    with path.open("r" if replay else "x", encoding="utf-8") as file:
        for lang, name, layout, task, expected, prompt in rows:
            trial = dict(author=author, suite=suite, language=lang, case=name, layout=layout,
                         task=task, expected=expected, request=prompt)
            if replay:
                record = json.loads(file.readline(), object_pairs_hook=local_model.unique_fields)
            else:
                record = dict(trial, **propose(author, prompt, layout), passed=None)
            ok = score(trial, record)
            if replay:
                if record["passed"] is not ok:
                    raise ValueError(f"Incorrect score for {lang} {name}")
            else:
                record["passed"] = ok
                print(json.dumps(record, ensure_ascii=False, allow_nan=False), file=file, flush=True)
            results.append(ok)
            outcomes[record["outcome"]] += 1
            for group in ("all", lang, "no edit" if task == "decline" else "edit"):
                totals[group] += 1
                passed[group] += int(ok)
            print(lang, name, record["outcome"], "pass" if ok else "miss", flush=True)
        if replay and file.readline():
            raise ValueError("Extra trials")

    if suite in PAIRED:
        totals["complete pairs"] = len(rows) // 2
        passed["complete pairs"] = sum(a and b for a, b in zip(results[::2], results[1::2]))
    print(author, suite, "clarifications", outcomes["clarify"], "errors", outcomes["error"])
    for group in sorted(totals):
        print(group, passed[group], "/", totals[group])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author", choices=AUTHORS, required=True)
    parser.add_argument("--suite", choices=SUITES, required=True)
    files = parser.add_mutually_exclusive_group(required=True)
    files.add_argument("--out", type=Path)
    files.add_argument("--replay", type=Path)
    args = parser.parse_args()
    run(args.out or args.replay, args.author, args.suite, args.replay is not None)
