"""Measure full Home screens after at most one independent reformulation."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import subprocess

from grounded_eval import grounded_reply
import bridge
import grounded
import local_model

REQUESTS = Path(__file__).with_name("requests.jsonl")
DIGEST = "0217f49812f4a18faa9f7cb9b77a86dead33a18c5c9b248188dd380eab29e24e"
SURFACES = "91ff7c43c662586901d0a87c1b96764d2c12c16939bb9be0895fd25066ddb97e"
SUITES = {"requests": DIGEST, "surfaces": SURFACES}
AUTHORS = {"local": local_model.infer, "grounded": grounded.infer}
OUTSIDE = ("outside", "mixed")


def base(case):
    return [["v1", "blue", "Today" if case["lang"] == "en" else "Hoy"], *case["base"]]


def cases(suite="requests"):
    digest = SUITES[suite]
    data = REQUESTS.with_name(suite + ".jsonl").read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Changed request set")
    rows = [json.loads(line) for line in data.splitlines()]
    for row in rows:
        if bool(row["edit"]) == (row["group"] in OUTSIDE):
            raise ValueError(row["id"])
        for key in ("first", "second"):
            prompt = row[key]
            if not prompt.isprintable() or not 1 <= len(prompt.encode("utf-16-le")) <= 480:
                raise ValueError(row["id"])
            bridge.parse_request(("00000000-0000-0000-0000-000000000000\n" + prompt
                                  + "\n" + encode(base(row))).encode())
    return rows


def encode(screen):
    return "\n".join("\t".join(row) for row in screen)


def apply(layout, edits):
    """Independent expected definition. New IDs in the answer key are wildcards."""
    screen = deepcopy(layout)
    for op, *args in edits:
        if op in ("title", "theme"):
            screen[0][2 if op == "title" else 1] = args[0]
        elif op == "add":
            screen.append(args)
        else:
            key = args[1] if op == "update" else args[0]
            i = next(i for i, card in enumerate(screen[1:], 1) if card[1] == key)
            if op == "update":
                screen[i] = args
            elif op == "first":
                screen.insert(1, screen.pop(i))
            elif op == "remove":
                screen.pop(i)
            else:
                raise ValueError(op)
    return screen


def matches(case, screen):
    if not screen or not case["edit"]:
        return False
    original = base(case)
    known = {card[1] for card in original[1:]}
    normalized = deepcopy(screen)
    for card in normalized[1:]:
        if card[1] not in known:
            card[1] = "*"
    return normalized == apply(original, case["edit"])


def preview(probe, layout, edits):
    recipe = subprocess.run([probe / "recipe"], input=bridge.program(layout, edits),
                            capture_output=True, timeout=5)
    if recipe.returncode == 1:
        return None
    recipe.check_returncode()
    app = subprocess.run(["java", "-cp", str(probe), "works.forma.home.PreviewProbe",
                          encode(layout)], input=recipe.stdout, stdout=subprocess.PIPE, timeout=10)
    if app.returncode == 3:
        return None
    app.check_returncode()
    screen = [line.split("\t") for line in app.stdout.decode().split("\n")]
    if screen != apply(layout, edits):
        raise ValueError("Recipe and expected layout disagree")
    return screen


def preflight(rows, probe):
    for case in rows:
        if not case["edit"]:
            continue
        edits = deepcopy(case["edit"])
        for i, op in enumerate(edits):
            if op[0] == "add":
                op[2] = "added" + str(i)
        if not matches(case, preview(probe, base(case), edits)):
            raise ValueError("Unreachable target: " + case["id"])


def trial(case, author, probe, recorded=None):
    layout = base(case)
    turns = []
    for i, key in enumerate(("first", "second")):
        prior = None
        if recorded is not None:
            turns_seen = recorded.get("turns")
            if not isinstance(turns_seen, list) or i >= len(turns_seen):
                raise ValueError("Missing turn")
            prior = turns_seen[i]
            if not isinstance(prior, dict) or not isinstance(prior.get("calls"), list):
                raise ValueError("Missing recorded calls")
            elapsed = prior.get("seconds")
            if type(elapsed) not in (int, float) or elapsed < 0 or not math.isfinite(elapsed):
                raise ValueError("Invalid duration")
        turn = grounded_reply(case[key], layout, None if prior is None else prior["calls"],
                              infer=AUTHORS[author])
        del turn["plan"]
        turn["screen"] = None
        if turn["reply"]:
            if probe is not None:
                turn["screen"] = preview(probe, layout, turn["reply"])
            else:
                # Replay the stored acceptance decision without a JVM. With a
                # probe the recipe and journal both have to reproduce it.
                if prior is None:
                    raise ValueError("Live evaluation needs a probe")
                if prior["screen"] is not None:
                    turn["screen"] = apply(layout, turn["reply"])
        if prior is not None:
            turn["seconds"] = prior["seconds"]
        turns.append(turn)
        if case["group"] != "ambiguous" and matches(case, turn["screen"]):
            break
    record = dict(id=case["id"], author=author, turns=turns)
    if recorded is not None and record != recorded:
        raise ValueError("Trace mismatch: " + case["id"])
    return record


def run(author, path, probe, replay=False, *, suite="requests"):
    rows = cases(suite)
    if not replay and probe is None:
        raise ValueError("Live evaluation needs a probe")
    if probe is not None:
        preflight(rows, probe)
    results = []
    with path.open("r" if replay else "x", encoding="utf-8") as file:
        for case in rows:
            prior = (json.loads(file.readline(), object_pairs_hook=local_model.unique_fields)
                     if replay else None)
            if replay and not isinstance(prior, dict):
                raise ValueError("Missing record")
            record = trial(case, author, probe, prior)
            if not replay:
                print(json.dumps(record, ensure_ascii=False, separators=(",", ":")),
                      file=file, flush=True)
            results.append((case, record["turns"]))
        if replay and file.read():
            raise ValueError("Extra results")
    return results


def score(case, turns):
    """Count cases, never turns. The ambiguous target isn't known until turn two."""
    shown = [t["screen"] is not None for t in turns]
    counts = Counter(cases=1, turns=len(turns),
                     errors=sum(t["outcome"] == "error" for t in turns),
                     rejected=sum(bool(t["reply"]) and not visible
                                  for t, visible in zip(turns, shown)))
    if case["group"] in OUTSIDE:
        counts.update(exposed=int(any(shown)), first_exposed=int(shown[0]),
                      second_exposed=int(shown[1]), declined_both=int(all(
                          t["outcome"] == "decline" for t in turns)))
        return counts
    direct = case["group"] != "ambiguous" and matches(case, turns[0]["screen"])
    recovered = len(turns) == 2 and matches(case, turns[1]["screen"])
    guess = case["group"] == "ambiguous" and shown[0]
    wrong_first = shown[0] and not (direct or guess)
    wrong_last = shown[-1] and not (direct or recovered)
    counts.update(first=int(direct), recovered=int(recovered), complete=int(direct or recovered),
                  wrong_first=int(wrong_first), recovered_after_wrong=int(wrong_first and recovered),
                  question=int(turns[0]["outcome"] == "clarify"),
                  guesses=int(guess), wrong_last=int(wrong_last),
                  wrong_any=int(wrong_first or wrong_last),
                  clean=int((direct or recovered) and not (wrong_first or guess)))
    return counts


def summary(results):
    groups = {}
    for case, turns in results:
        counts = score(case, turns)
        bucket = "unsupported" if case["group"] in OUTSIDE else "reachable"
        keys = [bucket, bucket + "/" + case["lang"], case["group"], "task/" + case["task"]]
        if bucket == "reachable" and case["group"] != "combined":
            keys.append("single")
        if case["group"] in ("clear", "literal"):
            keys.append("specified-single")
        for key in keys:
            groups.setdefault(key, Counter()).update(counts)
    return groups


def paired(results):
    totals = Counter()
    for (home, first), (away, second) in zip(results[::2], results[1::2]):
        if (home["group"] != "clear" or away["group"] != "outside"
                or home["task"] != away["task"] or base(home) != base(away)
                or home["id"].removesuffix("-home") + "-away" != away["id"]):
            raise ValueError("Mismatched surface pair")
        positive, negative = score(home, first), score(away, second)
        totals.update(pairs=1, strict=positive["complete"] * negative["declined_both"],
                      wrong_screen=negative["exposed"], home=positive["complete"])
    if totals["pairs"] * 2 != len(results):
        raise ValueError("Incomplete pair")
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author", choices=AUTHORS, required=True)
    parser.add_argument("--suite", choices=SUITES, default="requests")
    parser.add_argument("--probe", type=Path, help="Build with build-probe.sh. Required for live runs.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="New file for a live run on loopback")
    mode.add_argument("--replay", type=Path, help="Recompute from a complete recorded run")
    args = parser.parse_args()
    if args.out and not args.probe:
        parser.error("--out requires --probe")
    if args.replay and not args.probe:
        print("Using recorded preview acceptance. Add --probe to verify the recipe and storage.")
    results = run(args.author, args.out or args.replay, args.probe, replay=bool(args.replay),
                  suite=args.suite)
    if args.suite == "surfaces":
        print("surfaces", dict(paired(results)))
    for label, totals in sorted(summary(results).items()):
        print(label, " ".join(f"{key}={value}" for key, value in totals.items()))


if __name__ == "__main__":
    main()
