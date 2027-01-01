"""Exercise the local author on synthetic everyday layouts. No private state."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "home"))
from local_model import infer, InferenceUnavailable


def screen(name, language):
    en = language == "en"
    pages = {
        "empty": [],
        "desk": [["count", "read", "Reading" if en else "Lectura", "5"],
                 ["count", "walk", "Walks" if en else "Caminatas", "7"]],
        "bag": [["check", "lights", "Bike lights" if en else "Luces", "-"],
                ["check", "lock", "Lock" if en else "Candado", "-"]],
        "time": [["clock", "shift", "Shift" if en else "Turno", "Europe/London"],
                 ["clock", "tokyo", "Tokyo" if en else "Tokio", "Asia/Tokyo"]],
        "full": [["check", f"slot{i}", f"Item {i}", "-"] for i in range(8)]
    }
    return [["v1", "blue", "Today" if en else "Hoy"], *pages[name]]


def cases(suite="everyday"):
    path = HERE / (suite + ".tsv")
    with path.open(encoding="utf-8") as file:
        for lang, case, page, task, expected, prompt in csv.reader(file, delimiter="\t"):
            yield lang, case, screen(page, lang), task, expected, prompt


def matches(base, task, expected, reply):
    if task == "decline":
        return reply == []
    if not isinstance(reply, list) or not reply:
        return False
    if task in ("list", "note"):
        labels = expected.split(",") if task == "list" else [expected]
        kind = "check" if task == "list" else "note"
        taken = {row[1] for row in base[1:]}
        if len(reply) != len(labels) or len(taken) + len(labels) > 8:
            return False
        for op, label in zip(reply, labels):
            if not (isinstance(op, list) and len(op) == 5 and op[:2] == ["add", kind]
                    and isinstance(op[2], str) and re.fullmatch("[a-z][a-z0-9_]{0,23}", op[2])
                    and op[2] not in taken and op[3:] == [label, "-"]):
                return False
            taken.add(op[2])
        return True
    if task == "first":
        return reply == [["first", expected]]
    key, value = expected.split(",")
    card = next(row.copy() for row in base[1:] if row[1] == key)
    card[{"rename": 2, "zone": 3, "goal": 3}[task]] = value
    return reply == [["update", *card]]


def run(path, replay=False, suite="everyday"):
    trials = list(cases(suite))
    totals, passed = Counter(), Counter()
    with path.open("r" if replay else "x", encoding="utf-8") as file:
        for lang, name, base, task, expected, prompt in trials:
            record = dict(language=lang, case=name, layout=base, request=prompt,
                          task=task, expected=expected)
            if replay:
                saved = json.loads(file.readline())
                if any(saved[k] != v for k, v in record.items()):
                    raise ValueError(f"Different case: {prompt}")
                reply, error = saved["reply"], saved["error"]
            else:
                start = time.monotonic()
                reply, error = None, None
                try:
                    reply = infer(prompt, base)
                except InferenceUnavailable:
                    raise
                except ValueError as exc:
                    error = type(exc).__name__
                record.update(reply=reply, error=error, seconds=round(time.monotonic() - start, 3))
            ok = error is None and matches(base, task, expected, reply)
            if replay:
                if saved["passed"] is not ok:
                    raise ValueError(f"Incorrect score: {prompt}")
            else:
                print(json.dumps(dict(record, passed=ok), ensure_ascii=False), file=file, flush=True)
            for group in (lang, "all", "no edit" if task == "decline" else "edit"):
                totals[group] += 1
                passed[group] += int(ok)
            print(lang, name, "pass" if ok else error or repr(reply), flush=True)
        if replay and file.readline():
            raise ValueError("Extra trials")
    for group in sorted(totals):
        print(group, passed[group], "/", totals[group])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    files = parser.add_mutually_exclusive_group(required=True)
    files.add_argument("--out", type=Path)
    files.add_argument("--replay", type=Path)
    parser.add_argument("--suite", choices=("everyday", "paraphrases", "transfer", "followup"), default="everyday")
    args = parser.parse_args()
    run(args.out or args.replay, args.replay is not None, args.suite)
