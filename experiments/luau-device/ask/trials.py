"""Measure routing separately from answer quality on fixed synthetic conversations."""
import argparse
import json
from pathlib import Path
import time

from chat import APPS
from router import remember, resolve

DECK = Path(__file__).with_suffix(".jsonl")
ACTIONS = {"open", "app_info", "app_notifications", "settings", "home"}


def measure(case, ask=resolve):
    history, replies = [], []
    for key in ("first", "correction"):
        prompt = case[key]
        start = time.monotonic()
        result = ask(dict(prompt=prompt, app=case["app"], shared=case["shared"],
                          apps=APPS, history=list(history)))
        replies.append(dict(result, seconds=round(time.monotonic() - start, 2)))
        history.append(remember(prompt, result))
    return {"case": case, "replies": replies}


def score(record):
    case, replies = record["case"], record["replies"]
    same = [r["kind"] == case["expected"] and r["target"] == case["target"] for r in replies]
    # The second question always runs to make human review possible, even after a hit.
    wrong = any(not ok and r["kind"] in ACTIONS for ok, r in zip(same, replies))
    return same[0], any(same), wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deck", type=Path, default=DECK, help="Synthetic scenarios in JSON Lines format")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--out", type=Path, help="Record both turns with a running local model")
    source.add_argument("--replay", type=Path, help="Read a complete recording for this exact deck")
    parser.add_argument("--review", action="store_true", help="Print both answers and the human rubric")
    args = parser.parse_args()
    cases = [json.loads(line) for line in args.deck.read_text(encoding="utf-8").splitlines()]
    if args.out:
        records = []
        with args.out.open("x", encoding="utf-8") as file:
            for n, case in enumerate(cases, 1):
                record = measure(case)
                records.append(record)
                print(json.dumps(record, ensure_ascii=False), file=file, flush=True)
                print(f"{n}/{len(cases)}", flush=True)
    else:
        records = [json.loads(line) for line in args.replay.read_text().splitlines()]
        if [r["case"] for r in records] != cases or any(len(r["replies"]) != 2 for r in records):
            parser.error("Incomplete or different trial deck")
    for n, record in enumerate(records, 1):
        case = record["case"]
        if args.review:
            print(n, case["app"], case["shared"], case["rubric"])
            for key, result in zip(("first", "correction"), record["replies"]):
                print(" ", case[key], "→", result["kind"], result["target"], result["text"])
    first, either, wrong = map(sum, zip(*(score(r) for r in records)))
    print(f"{len(cases)} scenarios. Correct route on first turn {first}, by second turn {either}.")
    print(f"Wrong action proposed on either turn in {wrong} scenarios. Review answer quality manually.")


if __name__ == "__main__":
    main()
