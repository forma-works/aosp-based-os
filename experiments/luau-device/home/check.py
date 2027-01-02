"""Exercise the actual Android Home lab using synthetic data and offline replies or opt-in local inference."""
import argparse
from contextlib import contextmanager
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import uuid
from xml.etree import ElementTree

from bridge import ClarificationNeeded, Guest, HERE, PACKAGE
from probes import check_recipe

sys.path.insert(0, str(HERE.parent / "eval"))
from guest import deploy

FIRST = "Mint trip with Buenos Aires time and six cups"
TRAVEL = [["title", "Viaje"], ["theme", "mint"],
          ["add", "clock", "ba", "Buenos Aires", "America/Argentina/Buenos_Aires"],
          ["add", "count", "water", "Water", "6"]]
PACK = "Add a passport checklist item"
PASSPORT = [["add", "check", "passport", "Passport", "-"]]
EDIT = "Eight cups and Rome time in night mode"
NIGHT = [["theme", "night"], ["update", "count", "water", "Water", "8"],
         ["add", "clock", "rome", "Rome", "Europe/Rome"]]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


class Device(Guest):
    def __init__(self, serial, evidence):
        super().__init__(serial)
        self.out = evidence
        self.out.mkdir(parents=True, exist_ok=False)
        self.remote = "/data/local/tmp/home-" + uuid.uuid4().hex

    def log(self, message):
        print(message, flush=True)
        with (self.out / 'trace.txt').open('a') as f:
            print(message, file=f)

    def launch(self):
        self.shell("am", "start", "-W", "--user", "0", "-n", PACKAGE + "/.Home")

    def wait_for_install(self):
        # Installation success alone does not guarantee the activity is resolvable.
        deadline = time.monotonic() + 20
        while True:
            result = self.shell("cmd", "package", "resolve-activity", "--brief", "--user", "0",
                                "-n", PACKAGE + "/.Home", check=False).decode().strip()
            if result.endswith((PACKAGE + "/.Home", PACKAGE + "/" + PACKAGE + ".Home")):
                return
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Launcher unavailable after install: {result}")
            time.sleep(.5)

    def snapshot(self, name):
        data = subprocess.run([*self.adb, "exec-out", "screencap", "-p"],
                              capture_output=True, timeout=15, check=True).stdout
        require(data.startswith(b"\x89PNG"), "Invalid screenshot")
        (self.out / (name + ".png")).write_bytes(data)

    def screen(self, *expected, capture=None, absent=(), package=PACKAGE):
        path = self.remote + ".xml"
        until = time.monotonic() + 16
        while True:
            self.shell("rm", "-f", path)
            self.shell("uiautomator", "dump", path, check=False)
            raw = self.shell("cat", path, check=False)
            nodes = {}
            if raw:
                for n in ElementTree.fromstring(raw).iter("node"):
                    if n.get("package") != package:
                        continue
                    for key in ("text", "content-desc", "class"):
                        if n.get(key):
                            nodes[n.get(key).casefold()] = n
            if nodes and all(label.casefold() in nodes for label in expected):
                require(all(s.casefold() not in nodes for s in absent), f"Unexpected control in {capture}")
                if capture:
                    self.snapshot(capture)
                    self.log("PASS " + capture + " " + str(expected))
                return nodes
            if time.monotonic() >= until:
                self.snapshot("failure")
                shown = [t for t in nodes if not t.startswith("android.")]
                raise RuntimeError(f"Expected {expected} in {package}, saw {shown}")

    def tap(self, label, nodes=None):
        if nodes is None:
            nodes = self.screen(label)
        control = nodes[label.casefold()]
        require(control.get("enabled") == "true", f"Disabled control {label}")
        left, top, right, bottom = map(int, re.findall(r"\d+", control.get("bounds")))
        self.shell("input", "tap", str((left + right) // 2), str((top + bottom) // 2))

    def ask(self, prompt):
        require(re.fullmatch("[a-zA-Z0-9 ]+", prompt), "Use synthetic input only")
        self.tap("Ask Forma")
        self.tap("android.widget.EditText")
        self.shell("input", "text", prompt.replace(" ", "%s"))
        controls = self.screen("Request preview")
        self.tap("Request preview", controls)
        self.screen("Cancel request")
        ticket, actual, base = self.request()
        require(actual == prompt, f"Input mismatch: {actual!r} vs {prompt!r}")
        return ticket, base

    def revise(self, prior, revised, saved, capture):
        require(re.fullmatch("[a-zA-Z0-9 ]+", revised), "Use synthetic input only")
        ticket, prompt, context = prior
        self.tap("Edit request")
        draft = self.screen(prompt, "Request preview", "Cancel", capture=capture)
        require(draft["android.widget.edittext"].get("text") == prompt, "Wrong draft")
        require(self.pending() is None and self.saved() == saved, "Opening the draft changed state")
        self.tap("android.widget.EditText", draft)
        # Tapping a wrapped draft puts the caret in the middle and starts the
        # keyboard animation. Wait for the focused editor to settle before
        # moving the caret. ADB can return before the IME has applied the move.
        def settled_editor():
            field = self.screen(prompt, "Request preview")["android.widget.edittext"]
            require(field.get("focused") == "true" and field.get("text") == prompt,
                    "Draft lost focus or changed during selection")
        settled_editor()
        append = revised.startswith(prompt)
        self.shell("input", "keycombination", "KEYCODE_CTRL_LEFT",
                   "KEYCODE_MOVE_END" if append else "KEYCODE_A")
        settled_editor()
        text = revised[len(prompt):] if append else revised
        self.shell("input", "text", text.replace(" ", "%s"))
        self.tap("Request preview", self.screen(revised, "Request preview"))
        self.screen("Cancel request", absent=["Edit request"])
        fresh, actual, layout = self.request()
        require(fresh != ticket and actual == revised and layout == context, "Wrong revised request")
        return fresh, actual, layout

    def propose(self, prompt, edits):
        self.ask(prompt)
        def author(actual, base):
            require(prompt == actual, "Mismatched prompt")
            return edits
        return self.respond(self.remote, author)

    def saved(self):
        return self.shell("run-as", PACKAGE, "cat", "files/home").decode()

    def launcher(self):
        # resolve-activity can return a transient setup screen instead of the role holder.
        holder = self.shell("cmd", "role", "get-role-holders", "--user", "0",
                            "android.app.role.HOME").decode().strip()
        require(not holder or re.fullmatch(r"[a-zA-Z0-9_.]+", holder), "Ambiguous HOME role")
        return holder

    @contextmanager
    def capture(self, enabled, name="home"):
        if not enabled:
            yield
            return
        mp4, pid = self.remote + ".mp4", self.remote + ".pid"
        recorder = subprocess.Popen([*self.adb, "shell", "-T",
            f"echo $$ > {pid}; exec screenrecord --size 720x1600 --bit-rate 4000000 --time-limit 170 {mp4}"])
        try:
            yield
        finally:
            try:
                if recorder.poll() is None:
                    number = self.shell("cat", pid, check=False).decode().strip()
                    if number.isdecimal() and self.shell("cat", "/proc/" + number + "/comm",
                                                        check=False).strip() == b"screenrecord":
                        self.shell("kill", "-2", number, check=False)
                recorder.wait(timeout=20)
                subprocess.run([*self.adb, "pull", mp4, self.out / (name + ".mp4")], timeout=20, check=True)
            finally:
                if recorder.poll() is None:
                    recorder.kill()
                    recorder.wait()
                self.shell("rm", "-f", mp4, pid, check=False)


def app_round_trip(d, previous=None):
    """Use only the system apps on the fresh, account-free emulator."""
    d.tap("Apps")
    # Only a test driver uses the drawer. No package or app content goes to the author.
    packages = {"Clock": "deskclock", "Calculator": "calculator2", "Files": "documentsui",
                "Contacts": "contacts", "Calendar": "calendar"}
    until = time.monotonic() + 15
    while True:
        nodes = d.screen("All apps", "Back to home")
        label = next((name for name in packages if name != previous and name.casefold() in nodes), None)
        if label:
            break
        require(time.monotonic() < until, "Need two distinct visible stock apps")
    d.tap(label, nodes)
    package = r"com\.(?:google\.)?android\." + packages[label]
    until = time.monotonic() + 15
    while not re.search(r"mCurrentFocus=.*\b" + package + "/",
                        d.shell("dumpsys", "window").decode(errors="replace")):
        require(time.monotonic() < until, "Did not reach " + label)
        time.sleep(.3)
    d.shell("input", "keyevent", "KEYCODE_HOME")
    d.screen("Apps", "Settings")
    d.log("PASS returned from " + label + " using system Home")
    return label


def journey(d, app_switch=False):
    d.propose(FIRST, TRAVEL)
    nodes = d.screen("PREVIEW", "Viaje", "Buenos Aires", "0 / 6", "Discard", capture="preview")
    require(nodes["add water"].get("enabled") == "false", "Preview is interactive")
    d.tap("Discard", nodes)
    d.screen("My day", "Discarded", absent=["Water"], capture="discard")
    d.propose(FIRST, TRAVEL)
    d.tap("Save layout")
    d.screen("Saved on this device", "0 / 6", capture="travel")
    d.propose(PACK, PASSPORT)
    d.tap("Save layout")
    for value in (0, 1):
        nodes = d.screen(f"{value} / 6", "Add Water", "Passport", "Ask Forma")
        d.tap("Add Water", nodes)
    d.tap("Passport", d.screen("2 / 6", "Passport"))
    nodes = d.screen("2 / 6", "Passport", capture="packed")
    require(nodes["passport"].get("checked") == "true", "Checkbox did not persist")
    before = d.saved()

    def ambiguous(*_):
        raise ClarificationNeeded()

    prompt = "Move one of my cards to the top"
    ticket, context = d.ask(prompt)
    d.respond(d.remote, ambiguous, (ticket, prompt, context))
    nodes = d.screen("Which card do you mean? Include its name.", "Edit request", "Ask Forma",
                     "Undo layout", "2 / 6", "Passport", capture="clarify",
                     absent=["PREVIEW", "Save layout", "Cancel request"])
    require(d.pending() is None and d.saved() == before and nodes["passport"].get("checked") == "true",
            "Clarification left a pending request or changed progress or undo")

    # The user can fix the request without retyping it or silently resending it.
    revised = d.revise((ticket, prompt, context), prompt + " namely Passport", before, "revise")
    d.respond(d.remote, lambda *_: [["first", "passport"]], revised)
    nodes = d.screen("PREVIEW", "Passport", "2 / 6", "Discard", absent=["Edit request"], capture="revised")
    require(nodes["passport"].get("checked") == "true" and d.saved() == before, "Revision changed state")
    d.tap("Discard", nodes)
    d.screen("Discarded", "Ask Forma", "Edit request", absent=["PREVIEW", "Save layout"])
    require(d.pending() is None and d.saved() == before, "Discarding a revision changed state")

    ticket, context = d.ask(EDIT)
    require(all(len(row) == 4 for row in context[1:]), "Live values leaked to author")
    # A legitimate-looking partial result omits the goal change. Only the
    # original request, never this proposed layout, should survive Discard.
    incomplete = d.respond(d.remote, lambda *_: [NIGHT[0], NIGHT[2]], (ticket, EDIT, context))
    nodes = d.screen("PREVIEW", "2 / 6", "Rome", "Passport", "Discard",
                     absent=["Edit request"], capture="partial-preview")
    if app_switch:
        previous = app_round_trip(d)
        nodes = d.screen("PREVIEW", "2 / 6", "Rome", "Passport", "Discard", capture="returned-preview")
        require(d.saved() == before and not d.pending(), "App switch committed the preview")
    d.tap("Discard", nodes)
    if app_switch:
        app_round_trip(d, previous)
    d.screen("Discarded", "Edit request", "Ask Forma", "2 / 6", "Passport",
             absent=["Rome", "Save layout", "PREVIEW"], capture="correctable")
    corrected = d.revise((ticket, EDIT, context), EDIT + " with Water at eight", before, "correct")
    d.deliver(ticket, incomplete)
    d.screen("Cancel request", "2 / 6", absent=["Rome", "Save layout", "Edit request"])
    require(d.pending() == corrected and d.saved() == before, "Old proposal replaced the correction")
    d.respond(d.remote, lambda *_: NIGHT, corrected)
    nodes = d.screen("PREVIEW", "2 / 8", "Rome", "Buenos Aires", "Passport", absent=["Edit request"],
                     capture="refined")
    require(before == d.saved() and nodes["passport"].get("checked") == "true", "Preview changed progress")
    d.tap("Save layout", nodes)
    nodes = d.screen("2 / 8", "Add Water", "Saved on this device", "Passport", absent=["Edit request"])
    require(nodes["passport"].get("checked") == "true", "Correction dropped a tick")
    d.tap("Add Water", nodes)
    d.screen("3 / 8", "Rome", capture="night")
    require(d.saved().startswith("v1\tnight\tViaje\n"), "Wrong saved theme")
    d.shell("am", "force-stop", PACKAGE)
    d.launch()
    nodes = d.screen("3 / 8", "Passport", "Rome", "Undo layout", capture="reopened")
    require(nodes["passport"].get("checked") == "true", "Lost tick after restart")
    d.tap("Undo layout", nodes)
    nodes = d.screen("3 / 6", "Previous layout restored", "Passport", absent=["Rome"], capture="undo")
    require(nodes["passport"].get("checked") == "true", "Lost tick on undo")
    require(d.saved().startswith("v1\tmint\tViaje\n"), "Wrong restored theme")


def recovery(d):
    before = d.saved()
    old, _ = d.ask("Make it blue")
    d.tap("Cancel request")
    d.screen("Request cancelled", "Ask Forma", absent=["Edit request", "PREVIEW"])
    fresh, _ = d.ask("Read my messages")
    d.deliver(old, b"v1\tblue\tStale")
    d.screen("Cancel request", "3 / 6", absent=["Stale", "Save layout"], capture="late")
    d.deliver(fresh, b"v1\tblue\tBad\nmessages\tprivate\tAll\t-")
    d.screen("This change is unsupported. Your home is unchanged.", "3 / 6", capture="invalid")
    ticket, context = d.ask("Set Water to nine")
    d.respond(d.remote, lambda *_: [["update", "count", "water", "Water", "6"]],
              (ticket, "Set Water to nine", context))
    d.screen("No supported change. Your home is unchanged.", "3 / 6", "Edit request",
             absent=["PREVIEW", "Save layout"], capture="unchanged")
    d.propose("Call my friends", [])
    nodes = d.screen("No supported change. Your home is unchanged.", "3 / 6", "Edit request", capture="declined")
    d.tap("Edit request", nodes)
    d.tap("Cancel", d.screen("Call my friends", "Request preview", "Cancel"))
    d.screen("Ask Forma", "Edit request", absent=["PREVIEW", "Cancel request"])
    require(d.pending() is None, "Cancelling a draft sent a request")
    require(before == d.saved(), "Failed proposals wrote to disk")
    d.shell("am", "force-stop", PACKAGE)
    d.launch()
    d.screen("Ask Forma", "3 / 6", "Passport", absent=["Edit request", "PREVIEW"])
    d.propose("Plum study board with chapters and review note",
              [["title", "Study"], ["theme", "plum"], ["remove", "ba"], ["remove", "passport"],
               ["remove", "water"], ["add", "note", "memo", "Review today's notes", "-"],
               ["add", "count", "chapters", "Chapters", "12"], ["first", "chapters"]])
    d.tap("Save layout")
    d.tap("Add Chapters", d.screen("Study", "Add Chapters", "Ask Forma"))
    d.screen("1 / 12", "Review today's notes", absent=["Water"], capture="study")
    d.tap("Undo layout")
    d.screen("3 / 6", "Passport", "Viaje", capture="restore-removed")
    d.shell("am", "force-stop", PACKAGE)
    d.shell("run-as", PACKAGE, "tee", "files/home", data=b"unsupported version")
    d.launch()
    d.screen("Reset storage", "Settings", "Apps", absent=["Ask Forma"], capture="damaged")
    d.tap("Reset storage")
    d.tap("Cancel")
    require(d.saved() == "unsupported version", "Recovery wiped data without approval")
    d.tap("Reset storage")
    d.tap("Reset")
    d.screen("My day", "Original home restored", "Ask Forma", capture="reset")


def check_keyguard(device):
    # A booted guest can still be behind the swipe screen. Do not attempt to
    # unlock it. Older images without this diagnostic still run the UI checks.
    policy = device.shell("dumpsys", "window", "policy", check=False)
    if re.search(rb"(?m)^\s*KeyguardServiceDelegate\s+showing=true\s*$", policy):
        raise RuntimeError("Unlock the Android guest before running Home checks. No APK installed.")


def exercise(args):
    d = Device(args.serial, args.evidence)
    require(not d.shell("pm", "path", PACKAGE, check=False).strip(), "Select a clean guest")
    require(d.shell("am", "get-current-user").strip() == b"0", "Select an owner-user guest")
    check_keyguard(d)
    original = d.launcher() if args.as_home else None
    require(original != "com.google.android.googlesdksetup", "Finish Android setup before testing HOME")
    d.log(d.shell("getprop", "ro.build.fingerprint").decode().strip())
    d.log("APK " + hashlib.sha256(args.apk.read_bytes()).hexdigest())
    cache = Path.home() / ".cache/forma-luau-device"
    cache.mkdir(parents=True, exist_ok=True)
    installed = False
    try:
        with tempfile.TemporaryDirectory() as work:
            deploy(cache, Path(work), d.adb, d.remote)
        subprocess.run([*d.adb, "install", "--no-incremental", "--user", "0", args.apk],
                       timeout=60, check=True)
        installed = True
        d.wait_for_install()
        d.launch()
        d.screen("Ask Forma", "My day", capture="initial")
        if args.as_home:
            d.log("Initial HOME holder " + (original or "(none)"))
            d.shell("cmd", "package", "set-home-activity", PACKAGE + "/.Home")
            require(d.launcher() == PACKAGE, "Home not assigned")
            d.tap("Apps")
            d.screen("All apps", "Back to home", "android.widget.ListView", capture="drawer")
            d.tap("Back to home")
            d.tap("Settings")
            d.screen(package="com.android.settings")
            d.shell("input", "keyevent", "KEYCODE_HOME")
            d.screen("My day", "Ask Forma", capture="system-home")
        if args.journey:
            import routines
            with d.capture(args.record, args.journey):
                if args.journey == "grounded":
                    routines.grounded(d)
                else:
                    routines.planned(d)
        elif args.everyday:
            import routines
            with d.capture(args.record, "everyday"):
                if args.live:
                    routines.scoped_previews(d)
                    routines.packing(d)
                    routines.clocks(d)
                else:
                    routines.counters(d)
        else:
            import spending
            if not args.live:
                with d.capture(args.record):
                    journey(d, args.app_switch)
                recovery(d)
                check_recipe(d)
            with d.capture(args.record, "expenses"):
                spending.journey(d, args.live)
            if not args.live:
                spending.recovery(d)
    finally:
        try:
            if args.as_home and installed and d.launcher() == PACKAGE:
                if original:
                    d.shell("cmd", "role", "add-role-holder", "--user", "0", "android.app.role.HOME", original)
                else:
                    d.shell("cmd", "role", "remove-role-holder", "--user", "0", "android.app.role.HOME", PACKAGE)
        finally:
            d.shell("rm", "-f", d.remote, d.remote + ".xml", check=False)
            if installed:
                subprocess.run([*d.adb, "uninstall", PACKAGE], check=True, timeout=30)
        if args.as_home:
            holder = d.launcher()
            require(holder != PACKAGE and (not original or original == holder), "Original launcher not restored")
            d.log("Final HOME holder " + (holder or "(none)"))
    d.log("PASS")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--apk", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--as-home", action="store_true", help="Temporarily assign HOME on a disposable guest")
    parser.add_argument("--app-switch", action="store_true",
                        help="Return from two stock apps on an account-free test image with --as-home")
    parser.add_argument("--everyday", action="store_true", help="Run counters, or goal, checklist and clock requests with --live")
    parser.add_argument("--live", action="store_true", help="Use the local model for spending or everyday requests")
    parser.add_argument("--record", action="store_true", help="Capture the full synthetic screen")
    journeys = parser.add_mutually_exclusive_group()
    journeys.add_argument("--planned", dest="journey", action="store_const", const="planned",
                          help="Run the live intent and clarification journey")
    journeys.add_argument("--grounded", dest="journey", action="store_const", const="grounded",
                          help="Run live clarification, protected goal and bilingual checklist checks")
    args = parser.parse_args(argv)
    if args.app_switch and (not args.as_home or args.journey or args.everyday or args.live):
        parser.error("--app-switch needs the fixed --as-home journey")
    if args.journey and (args.everyday or args.live):
        parser.error(f"--{args.journey} is a separate live journey")
    return args


if __name__ == "__main__":
    args = parse_args()
    try:
        exercise(args)
    except subprocess.CalledProcessError as error:
        print(error.stdout, error.stderr, file=sys.stderr)
        raise
