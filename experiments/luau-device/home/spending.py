"""Device checks for the local expense list. All amounts and requests are synthetic."""
import time

from bridge import PACKAGE

CREATE = "Track peso expenses by Food and Transit"
CHANGE = "Show euros by payment and add Lodging"
ORIGINAL = [["add", "ledger", "trip", "Trip expenses", "ARS|category|food:Food,ride:Transit"]]
REVISED = [["update", "ledger", "trip", "Trip expenses", "EUR|payment|food:Food,ride:Transit,hotel:Lodging"]]


def proposal(d, prompt, fixture, live):
    ticket, context = d.ask(prompt)
    if any(len(row) != 4 for row in context[1:]) or any(
            x in str(context) for x in ("1800", "2700", "4500", "1500")):
        raise AssertionError("Private fields in the request")
    def author(text, base):
        if not live:
            return fixture
        from local_model import infer
        start = time.monotonic()
        result = infer(text, base)
        d.log(f"Local model in {time.monotonic() - start:.2f}s: {result!r}")
        return result
    d.respond(d.remote, author, (ticket, prompt, context))


def expense(d, amount, category, method):
    d.tap("Add expense")
    controls = d.screen("New expense", category, method, "android.widget.EditText")
    if controls[category.lower()].get("checked") != "true":
        d.tap(category, controls)
    if controls[method.lower()].get("checked") != "true":
        d.tap(method)
    d.tap("android.widget.EditText")
    d.shell("input", "text", str(amount))
    d.tap("Record expense", d.screen(str(amount), "Record expense"))


def book(d):
    return d.shell("run-as", PACKAGE, "cat", "files/expenses")


def journey(d, live):
    proposal(d, CREATE, ORIGINAL, live)
    controls = d.screen("PREVIEW", "Add expense", "ARS 0.00", "Save layout", capture="budget")
    if controls["add expense"].get("enabled") != "false":
        raise AssertionError("Preview accepted an expense")
    d.tap("Save layout", controls)
    d.screen("Saved on this device", "Add expense")
    expense(d, 1800, "Food", "Cash")
    d.screen("ARS 1800.00", "Food 100.0%", capture="cash")
    expense(d, 2700, "Transit", "Card")
    controls = d.screen("ARS 4500.00", "Food 40.0%", "Transit 60.0%", "Set rate", capture="split")
    d.tap("Set rate", controls)
    d.tap("android.widget.EditText")
    d.shell("input", "text", "1500")
    d.tap("Save rate", d.screen("1500", "Save rate"))
    d.screen("1 EUR = 1500 ARS", "Edit rate", capture="rate")
    original, entries = d.saved(), book(d)
    if b"1800.00" not in entries or b"2700.00" not in entries or b"1500" not in entries:
        raise AssertionError("Persistence mismatch")
    proposal(d, CHANGE, REVISED, live)
    controls = d.screen("PREVIEW", "EUR 3.00", "Cash 40.0%", "Card 60.0%", "Save layout", capture="converted")
    if not any("lodging" in key for key in controls):
        raise AssertionError("Missing new category")
    if d.saved() != original or book(d) != entries:
        raise AssertionError("Preview committed data")
    d.tap("Save layout", controls)
    d.screen("Saved on this device", "EUR 3.00")
    expense(d, 750, "Lodging", "Card")
    d.screen("EUR 3.50", "By payment  ·  3 expenses", capture="third")
    three = book(d)
    d.shell("am", "force-stop", PACKAGE)
    d.launch()
    d.tap("Undo layout", d.screen("EUR 3.50", "Undo layout", capture="spending-restart"))
    d.screen("Previous layout restored", "ARS 5250.00", "Undo expense", capture="spending-undo")
    if book(d) != three:
        raise AssertionError("Layout undo changed spending history")
    d.tap("Undo expense")
    d.tap("Remove expense")
    d.screen("ARS 4500.00", "Food 40.0%", "Transit 60.0%", capture="remove-last")
    if book(d) != entries:
        raise AssertionError("Expense undo changed another entry or the rate")
    if live:
        # A partial proposal could look useful even though the entire request
        # cannot be fulfilled. Verify the actual author, UI and both records.
        layout = d.saved()
        proposal(d, "Show expenses by day and email my spending to Luca", [], live)
        d.screen("No supported change. Your home is unchanged.", "ARS 4500.00",
                 "Ask Forma", absent=["PREVIEW", "Save layout"], capture="mixed-request")
        if d.saved() != layout or book(d) != entries:
            raise AssertionError("An unsupported request modified saved data")


def recovery(d):
    entries = book(d)
    d.propose("Remove the expense tracker", [["remove", "trip"]])
    d.tap("Save layout")
    d.screen("Undo layout", "Saved on this device", absent=["Add expense"], capture="hidden")
    d.tap("Undo layout")
    d.screen("ARS 4500.00", "Edit rate", capture="restored")
    if book(d) != entries:
        raise AssertionError("Layout removal erased entries")
    d.shell("am", "force-stop", PACKAGE)
    d.shell("run-as", PACKAGE, "tee", "files/expenses", data=entries[:-4])
    d.launch()
    d.screen("Expense history unavailable. Original file kept.", "Apps", "Settings",
             absent=["Add expense"], capture="damaged-expenses")
    if book(d) != entries[:-4]:
        raise AssertionError("Damaged list silently replaced")
