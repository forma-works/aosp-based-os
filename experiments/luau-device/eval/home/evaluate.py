"""Evaluate the author's edits against explicit expectations, independently of Android."""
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
from bridge import program
from local_model import infer, InferenceUnavailable

DECLINE = {"bank", "send", "rate", "write", "partial", "second", "ambiguous", "private"}


def cases(paired=False):
    if paired:
        with (HERE / "pairs.tsv").open(encoding="utf-8") as file:
            for kind, english, spanish in csv.reader(file, delimiter="\t"):
                yield kind, "en", english
                yield kind, "es-AR", spanish
        return
    with (HERE / 'cases.tsv').open(encoding="utf-8") as file:
        for kind, a, b, c, d in csv.reader(file, delimiter='\t'):
            for index, prompt in enumerate((a, b, c, d)):
                language = "en" if index < 2 else "es-AR"
                yield (kind, language, prompt)


def layout(kind, lang):
    english = lang == "en"
    base = [["v1", "blue", "My day" if english else "Mi día"]]
    if not kind.startswith("new-"):
        base.extend([
            ["clock", "rome", "Rome" if english else "Roma", "Europe/Rome"],
            ["ledger", "trip", "Expenses" if english else "Gastos",
             "ARS|category|" + ("food:Food,ride:Transit" if english else "food:Comida,ride:Transporte")],
            ["count", "water", "Water" if english else "Agua", "6"]
        ])
    return base


def spec(raw):
    currency, group, labels = raw.split("|")
    pairs = [p.split(":") for p in labels.split(",")]
    mapping = dict(pairs)
    if not (1 <= len(mapping) == len(pairs) <= 5 and all(
            re.fullmatch("[a-z]{1,10}", key) and len(value) <= 16 and
            all(word.isalpha() for word in value.split(" ")) for key, value in mapping.items())
            and len({name.casefold() for name in mapping.values()}) == len(mapping)):
        raise ValueError("Invalid categories")
    return currency, group, mapping


def passes(kind, lang, edits):
    base = layout(kind, lang)
    if kind in DECLINE:
        return edits == []
    if not isinstance(edits, list) or len(edits) != 1:
        return False
    try:
        program(base, edits)
        op = edits[0]
        if kind.startswith("new-"):
            action, card, key, label, arg = op
            if (action != "add" or not re.fullmatch("[a-z][a-z0-9_]{0,23}", key)
                    or len(label) > (100 if card == "note" else 36) or label != label.strip()):
                return False
            english = lang == "en"
            if kind == "new-clock":
                return card == "clock" and arg == "Europe/Rome"
            if kind == "new-count":
                return card == "count" and arg == "8" and ("water" if english else "agua") in label.lower()
            if kind == "new-check":
                return card == "check" and arg == "-" and label == ("Passport" if english else "Pasaporte")
            if kind == "new-note":
                return card == "note" and arg == "-" and label == ("Call Ana" if english else "Llamar a Ana")
            if card != "ledger":
                return False
            currency, grouping, cats = spec(arg)
            if kind == "new-ars":
                expected = {"Food", "Transit"} if english else {"Comida", "Transporte"}
                return (currency, grouping, set(cats.values())) == ("ARS", "category", expected)
            return (currency, grouping) == {"new-day": ("ARS", "day"), "new-eur": ("EUR", "payment")}[kind]
        exact = {"theme": ["theme", "night"], "reorder": ["first", "trip"],
                 "remove": ["remove", "rome"], "goal": ["update", *base[3][:-1], "8"]}
        if kind in exact:
            return op == exact[kind]
        if op[:4] != ["update", *base[2][:-1]] or len(op) != 5:
            return False
        currency, group, cats = spec(op[-1])
        _, _, original = spec(base[2][-1])
        if currency != ("EUR" if kind in ("euros", "combined") else "ARS"):
            return False
        if group != {"days": "day", "combined": "payment", "payment": "payment"}.get(kind, "category"):
            return False
        if kind == "add-category":
            extra = set(cats) - set(original)
            return (len(extra) == 1 and original.items() <= cats.items()
                    and cats[extra.pop()] == ("Lodging" if lang == "en" else "Alojamiento"))
        if kind == "rename":
            original["food"] = "Meals" if lang == "en" else "Comidas"
        return original == cats
    except (ValueError, KeyError, TypeError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pairs", action="store_true",
                        help="Use the separate 24-request paired suite instead of the original 100")
    parser.add_argument("--limit", type=int, metavar="N")
    args = parser.parse_args()
    trials = list(cases(args.pairs))
    count = 24 if args.pairs else 100
    if len(trials) != count or len({p for _, _, p in trials}) != count:
        raise ValueError(f"Expected {count} distinct requests")
    if args.limit is not None and not 1 <= args.limit <= count:
        parser.error(f"--limit must be between 1 and {count}")
    totals, passed, errors = Counter(), Counter(), 0
    with args.out.open("x", encoding="utf-8") as file:
        for kind, lang, prompt in trials[:args.limit]:
            start = time.monotonic()
            error, reply = None, None
            try:
                reply = infer(prompt, layout(kind, lang))
            except (OSError, ValueError) as problem:
                error = type(problem).__name__
                if isinstance(problem, (OSError, InferenceUnavailable)):
                    errors += 1
            ok = error is None and passes(kind, lang, reply)
            elapsed = round(time.monotonic() - start, 3)
            group = "decline" if kind in DECLINE else "create" if kind.startswith("new-") else "edit"
            for counter in (lang, group, "all"):
                totals[counter] += 1
                passed[counter] += int(ok)
            print(json.dumps(dict(intent=kind, language=lang, request=prompt, reply=reply,
                                  seconds=elapsed, passed=ok, error=error), ensure_ascii=False),
                  file=file, flush=True)
            print(f"{kind} {lang} {elapsed}s {'pass' if ok else error or 'mismatch'}", flush=True)
            if errors == 3:
                raise RuntimeError("Three transport errors, see the partial results")
    for group in sorted(totals):
        print(f"Score {group}: {passed[group]} / {totals[group]}")
    if errors:
        raise RuntimeError("Incomplete inference coverage")


if __name__ == "__main__":
    main()
