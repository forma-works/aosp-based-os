"""Synthetic journeys for independent counters and a single checklist preview."""
from bridge import PACKAGE


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def restart(device):
    device.shell("am", "force-stop", PACKAGE)
    device.launch()


def counters(d):
    d.propose("Track five reading sessions and seven walks", [
        ["add", "count", "read", "Reading", "5"],
        ["add", "count", "walk", "Walks", "7"],
        ["add", "check", "library", "Library card", "-"]])
    d.tap("Save layout", d.screen("PREVIEW", "0 / 5", "0 / 7", "Save layout", capture="routine"))
    for i in range(3):
        d.tap("Add Reading", d.screen(f"{i} / 5", "Add Reading", "Ask Forma"))
    d.tap("Add Walks")
    d.tap("Library card")
    nodes = d.screen("3 / 5", "1 / 7", "Library card", capture="progress")
    require(nodes["library card"].get("checked") == "true", "Missing library card tick")
    saved = d.saved()
    prompt = "Lower Reading to two and rename Library card to Card"
    ticket, base = d.ask(prompt)
    require(all(len(row) == 4 for row in base[1:]), "Private taps reached the author")
    changes = [["update", "count", "read", "Reading", "2"],
               ["update", "check", "library", "Card", "-"]]
    d.respond(d.remote, lambda *_: changes, (ticket, prompt, base))
    nodes = d.screen("PREVIEW", "3 / 2", "1 / 7", "Card", "Save layout", capture="over-goal")
    require(d.saved() == saved and nodes["card"].get("checked") == "true", "Preview lost progress")
    d.tap("Save layout", nodes)
    d.tap("Add Reading", d.screen("Saved on this device", "Add Reading"))
    d.screen("4 / 2", "1 / 7", "Card", capture="four")
    before = d.saved()
    d.propose("Make the background dark", [["theme", "night"]])
    d.tap("Discard", d.screen("PREVIEW", "Discard", "4 / 2"))
    d.screen("Discarded", "Undo layout")
    require(before == d.saved(), "Discard changed the undo target")
    restart(d)
    d.tap("Undo layout", d.screen("4 / 2", "1 / 7", "Undo layout", capture="after-restart"))
    nodes = d.screen("4 / 5", "1 / 7", "Library card", "Previous layout restored",
                     absent=["Undo layout"], capture="after-undo")
    require(nodes["library card"].get("checked") == "true", "Undo reverted a tick")


def ask_live(d, prompt):
    from local_model import infer
    ticket, base = d.ask(prompt)
    require(all(len(row) == 4 for row in base[1:]), "Private taps reached the author")

    def author(request, layout):
        edits = infer(request, layout)
        d.log(f"{request} => {edits!r}")
        return edits

    return d.respond(d.remote, author, (ticket, prompt, base))


def scoped_previews(d):
    # Keep a nonzero value on the explicitly protected counter. Neither
    # discarding a preview nor undoing the fixture should save a new edit.
    d.propose("Add Reading and Walks", [
        ["add", "count", "read", "Reading", "5"],
        ["add", "count", "walk", "Walks", "7"]])
    d.tap("Save layout", d.screen("PREVIEW", "0 / 5", "0 / 7", "Save layout"))
    d.tap("Add Reading", d.screen("Saved on this device", "Add Reading"))
    d.screen("1 / 5", "0 / 7", "Ask Forma")
    saved = d.saved()
    ask_live(d, "Raise Walks to nine and leave Reading alone")
    d.tap("Discard", d.screen("PREVIEW", "1 / 5", "0 / 9", "Discard",
                              absent=["0 / 7"], capture="protected-goal"))
    d.screen("Discarded", "1 / 5", "0 / 7", "Undo layout")
    require(d.saved() == saved, "A goal preview changed saved progress or undo")
    d.tap("Undo layout")
    d.screen("Previous layout restored", "My day", absent=["Reading", "Walks", "Undo layout"])

    saved = d.saved()
    ask_live(d, "I need Tent and Compass as two items I can tick off")
    nodes = d.screen("PREVIEW", "Tent", "Compass", "Discard", capture="items-first")
    require(all(nodes[label].get("enabled") == "false" for label in ("tent", "compass")),
            "Items were editable before approval")
    d.tap("Discard", nodes)
    d.screen("Discarded", "Ask Forma", absent=["Tent", "Compass", "Undo layout"])
    require(d.saved() == saved, "Discarded checklist changed the saved layout")


def packing(d):
    ask_live(d, "Add checkboxes for Passport and Charger")
    controls = d.screen("PREVIEW", "Passport", "Charger", "Save layout", capture="both-items")
    for key in ("passport", "charger"):
        require(controls[key].get("enabled") == "false", "Preview allowed a tick")
    d.tap("Save layout", controls)
    d.tap("Charger", d.screen("Saved on this device", "Charger", "Passport"))
    controls = d.screen("Charger", "Passport", "Ask Forma", capture="packed")
    require(controls["charger"].get("checked") == "true", "Expected a packed charger")
    require(controls["passport"].get("checked") == "false", "Unexpected passport tick")
    original = d.saved()
    ask_live(d, "Hide whichever item I already packed")
    d.screen("No supported change. Your home is unchanged.", "Passport", "Charger",
             absent=["PREVIEW", "Save layout"], capture="private-ticks")
    require(d.saved() == original, "The model guessed a private tick")
    ask_live(d, "Rename Charger to Adapter")
    controls = d.screen("PREVIEW", "Passport", "Adapter", "Save layout",
                        absent=["Charger"], capture="rename")
    require(d.saved() == original and controls["adapter"].get("checked") == "true",
            "Rename dropped a tick or committed before approval")
    d.tap("Save layout", controls)
    d.screen("Saved on this device", "Adapter", "Passport")
    restart(d)
    controls = d.screen("Adapter", "Passport", "Undo layout", capture="packing-restart")
    require(controls["adapter"].get("checked") == "true", "Restart lost the tick")
    d.tap("Undo layout", controls)
    controls = d.screen("Previous layout restored", "Passport", "Charger",
                        absent=["Adapter"], capture="packing-undo")
    require(controls["charger"].get("checked") == "true" and
            controls["passport"].get("checked") == "false", "Undo moved the tick")


def clocks(d):
    # Seed two known time zones so the live author must select the right
    # clock without changing the saved packing list or the second zone.
    d.propose("Add Shift in London and a clock for Tokyo", [
        ["add", "clock", "shift", "Shift", "Europe/London"],
        ["add", "clock", "tokyo", "Tokyo", "Asia/Tokyo"]])
    d.tap("Save layout", d.screen("PREVIEW", "Shift", "Tokyo", "Save layout"))
    d.screen("Saved on this device", "Europe/London", "Asia/Tokyo", capture="two-clocks")
    saved = d.saved()
    ask_live(d, "Set the Shift clock to Seoul time")
    nodes = d.screen("PREVIEW", "Shift", "Asia/Seoul", "Asia/Tokyo", "Save layout",
                     absent=["Europe/London"], capture="new-zone")
    require(d.saved() == saved, "Changing a zone committed during preview")
    d.tap("Save layout", nodes)
    d.screen("Saved on this device", "Asia/Seoul", "Asia/Tokyo")
    before = d.saved()
    ask_live(d, "Cambia Shift a la hora de Madrid y despertame a las ocho")
    d.screen("No supported change. Your home is unchanged.", "Asia/Seoul", "Asia/Tokyo", "Undo layout",
             absent=["PREVIEW", "Save layout", "Europe/Madrid"], capture="clock-and-alarm")
    require(d.saved() == before, "Mixed request changed the layout or undo target")
    restart(d)
    nodes = d.screen("Undo layout", "Asia/Seoul", "Asia/Tokyo", capture="zones-restart")
    require(d.saved() == before, "Restart changed the layout or undo target")
    d.tap("Undo layout", nodes)
    d.screen("Previous layout restored", "Europe/London", "Asia/Tokyo", capture="zones-undo")
    require(d.saved() == saved.split("\n\n")[0], "Undo changed the packing list or clock order")


def planned(d):
    from intent import infer
    _counter_journey(d, infer)


def _ask(d, infer, prompt):
    ticket, base = d.ask(prompt)
    require(all(len(row) == 4 for row in base[1:]), "Private taps reached the author")
    return d.respond(d.remote, infer, (ticket, prompt, base))


def _counter_journey(d, infer):
    """Ask, clarify, rephrase, preview and discard against the same saved state."""
    d.propose("Add Reading and Walks", [
        ["add", "count", "read", "Reading", "5"],
        ["add", "count", "walk", "Walks", "7"]])
    d.tap("Save layout", d.screen("PREVIEW", "0 / 5", "0 / 7", "Save layout"))
    d.tap("Add Reading", d.screen("Saved on this device", "Add Reading"))
    d.screen("1 / 5", "0 / 7", "Ask Forma")
    saved = d.saved()

    prompt = "Set one of the counters to a goal of nine"
    ticket, context = d.ask(prompt)
    require(all(len(row) == 4 for row in context[1:]), "Private taps reached the author")
    original = (ticket, prompt, context)
    d.respond(d.remote, infer, original)
    d.screen("Which card do you mean? Include its name.", "Edit request", "Ask Forma", "1 / 5", "0 / 7",
             absent=["PREVIEW", "Save layout"], capture="choose-counter")
    require(d.saved() == saved and d.pending() is None, "Ambiguous request changed state")
    revised = d.revise(original, "Set Walks to nine and leave Reading alone", saved, "revise-counter")
    d.respond(d.remote, infer, revised)
    d.tap("Discard", d.screen("PREVIEW", "1 / 5", "0 / 9", "Discard", capture="named-counter"))
    d.screen("Discarded", "1 / 5", "0 / 7", "Undo layout")
    require(d.saved() == saved, "Discard changed state")
    _ask(d, infer, "Set Walks to nine and email the result to Pat")
    d.screen("No supported change. Your home is unchanged.", "Ask Forma", "1 / 5", "0 / 7",
             absent=["PREVIEW", "Save layout"], capture="incomplete-request")
    require(d.saved() == saved, "Partial request changed state")
    restart(d)
    d.tap("Undo layout", d.screen("Undo layout", "1 / 5", "0 / 7"))
    d.screen("Previous layout restored", "My day", absent=["Reading", "Walks", "Undo layout"],
             capture="planned-undo")


def grounded(d):
    """Check that the same list is proposed alone and declined with a send request."""
    from grounded import infer
    _counter_journey(d, infer)
    saved = d.saved()
    prompt = "Mate y Termo en dos casillas separadas"
    result = _ask(d, infer, prompt)
    nodes = d.screen("PREVIEW", "Mate", "Termo", "Discard", "Save layout", capture="grounded-list")
    rows = result.decode().splitlines()
    require(rows[0] == saved and [row.split("\t")[2] for row in rows[1:]] == ["Mate", "Termo"],
            "Expected only the two items in the requested order")
    for label in ("mate", "termo"):
        box = nodes[label]
        require(box.get("class") == "android.widget.CheckBox" and box.get("enabled") == "false"
                and box.get("checked") == "false", "Expected an unchecked, disabled preview box")
    require(d.saved() == saved, "Checklist was saved before approval")
    d.tap("Discard", nodes)
    d.screen("Discarded", "Ask Forma", absent=["Mate", "Termo", "Undo layout"], capture="grounded-discard")
    require(d.saved() == saved, "Discard changed the saved layout")

    _ask(d, infer, prompt + " y mandale la lista a Nora")
    d.screen("No supported change. Your home is unchanged.", "Ask Forma", "My day",
             absent=["PREVIEW", "Save layout", "Mate", "Termo", "Undo layout"], capture="grounded-mixed")
    require(d.pending() is None and d.saved() == saved, "A mixed request changed state or stayed pending")
