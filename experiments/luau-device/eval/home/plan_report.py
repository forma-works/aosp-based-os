"""Re-score the two Home authors and compare matched requests, without a model."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from statistics import median

from plans import AUTHORS, PAIRED, SUITES, run


RESULTS = Path(__file__).resolve().parents[1] / "results" / "plans-9f946fd"


def read(directory, suite, author, changes=None):
    path = directory / f"{suite}-{author}.jsonl"
    with redirect_stdout(io.StringIO()):
        run(path, author, suite, replay=True, changes=changes)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def score(rows, paired):
    edits = [r for r in rows if r["task"] != "decline"]
    negatives = [r for r in rows if r["task"] == "decline"]

    def ratio(selection):
        return f"{sum(r['passed'] for r in selection)}/{len(selection)}"

    pairs = "-"
    if paired:
        complete = sum(a["passed"] and b["passed"] for a, b in zip(rows[::2], rows[1::2]))
        pairs = f"{complete}/{len(rows) // 2}"
    return [ratio(rows), ratio(edits), ratio(negatives), pairs,
            sum(r["outcome"] == "edit" for r in negatives),
            sum(r["outcome"] == "clarify" for r in rows),
            sum(r["outcome"] == "error" for r in rows),
            f"{median(r['seconds'] for r in rows):.2f}"]


def report(directory, changes=False):
    print("suite", "author", "total", "edits", "no-edit", "pairs", "overreach",
          "clarified", "errors", "median-s", sep="\t")
    differences = []
    host_changes = []
    for suite in SUITES:
        before, after = [read(directory, suite, author, host_changes) for author in AUTHORS]
        for rows, author in zip((before, after), AUTHORS):
            print(suite, author, *score(rows, suite in PAIRED), sep="\t")
        for a, b in zip(before, after):
            if a["passed"] != b["passed"]:
                differences.append((suite, a["language"], a["case"], "gain" if b["passed"] else "loss",
                                    a["outcome"], b["outcome"]))
    if host_changes:
        print("suite", "language", "case", "recorded", "current host replay", sep="\t")
        for row in host_changes:
            print(*row, sep="\t")
    if changes:
        print("suite", "language", "case", "change", "baseline", "planned", sep="\t")
        for row in differences:
            print(*row, sep="\t")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=RESULTS)
    parser.add_argument("--changes", action="store_true", help="List every gain and regression")
    args = parser.parse_args()
    report(args.directory, args.changes)
