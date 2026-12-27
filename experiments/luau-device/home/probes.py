"""Independent checks for the data-to-Luau boundary on an installed guest runner."""
from itertools import permutations
import subprocess
import time

from bridge import program


def check_recipe(device):
    header = ["v1", "blue", "A day away"]
    cards = [
        ["check", "wallet", "¿Llevás la SUBE?", "-"],
        ["clock", "local", "Buenos Aires", "America/Argentina/Buenos_Aires"],
        ["note", "memo", 'Quote " and \\ and ]] and é', "-"],
        ["count", "books", "Chapters", "2"],
    ]
    started = time.monotonic()
    count = 0
    for order in permutations(cards):
        # A reorder, title and theme revision, independent content edit and deletion.
        edits = [["title", "Weekend"], ["theme", "plum"], ["first", "books"],
                 ["remove", "local"], ["update", "count", "books", "Chapters", "7"]]
        expected = [["v1", "plum", "Weekend"], ["count", "books", "Chapters", "7"]]
        expected.extend(c for c in order if c[1] in ("wallet", "memo"))
        source = program([header, *order], edits)
        actual = device.shell(device.remote, data=source, timeout=5)
        if actual != "\n".join("\t".join(c) for c in expected).encode():
            raise AssertionError(f"Unexpected result for {order!r}: {actual!r}")
        count += 1
    device.log(f"Recipe: {count} permutations in {time.monotonic() - started:.2f}s")
    invalid = [
        [["add", *cards[0]]],
        [["update", "note", "wallet", "Oops", "-"]],
        [["remove", "books"], ["add", *cards[3]]],
        [["first", "nonexistent"]],
        [["title", "One"], ["title", "Two"]],
        [["launch", "settings"]],
        [["theme", "night", "extra"]],
        [["remove", "local"], ["remove", "local"]],
        [["add", "note", f"more{i}", "Extra", "-"] for i in range(5)],
    ]
    for edits in invalid:
        try:
            device.shell(device.remote, data=program([header, *cards], edits), timeout=5)
        except subprocess.CalledProcessError as e:
            if e.returncode == 1 and b"assertion failed" in e.stderr:
                continue
            raise
        raise AssertionError(f"Unexpectedly accepted {edits}")
    device.log(f"Rejected {len(invalid)} invalid edit sets")
