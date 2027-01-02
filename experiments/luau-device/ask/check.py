"""Exercise Ask Forma on an unlocked, disposable, English-language Android guest."""
import argparse
from contextlib import contextmanager, ExitStack
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
from xml.etree import ElementTree

import listen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "viewer"))
import viewer

QUESTION = "What app am I in?"
CLOSE = "Close Ask Forma"
SETTINGS = "com.android.settings"
HOME = "works.forma.home"


class Phone(viewer.Guest):
    evidence = None

    def capture(self, name, package=listen.PACKAGE):
        # Opt in only on the fresh, synthetic CI guest. Never collect failure dumps.
        if self.evidence is None:
            return
        if not self.focused(package):
            raise RuntimeError("The assistant lost focus")
        png = self.run("exec-out", "screencap", "-p")
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise RuntimeError("No Android screenshot")
        with (self.evidence / (name + ".png")).open("xb") as file:
            file.write(png)

    def shell(self, *args):
        return self.run("shell", "-T", *args).strip()

    def focused(self, package, timeout=10):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            focus = self.shell("dumpsys window | grep -m 1 'mCurrentFocus=' || true")
            if viewer.foreground_package(focus) == package:
                return True
            time.sleep(.25)
        return False

    def controls(self, package):
        # Always read a fresh dump on stdout. Some guest builds cannot open /dev/stdout
        # directly from uiautomator. Use a unique file and remove it in the same shell.
        path = "/data/local/tmp/ask-" + uuid.uuid4().hex + ".xml"
        xml = self.shell(f"uiautomator dump {path} >/dev/null && cat {path}; rm -f {path}")
        if not xml:
            return {}
        labels = {}
        for node in ElementTree.fromstring(xml).iter("node"):
            if node.get("package") == package and node.get("enabled") == "true":
                for key in ("text", "content-desc", "class"):
                    if node.get(key):
                        labels[node.get(key).casefold()] = node
        return labels

    def screen(self, *expected, timeout=20, answer=None, package=listen.PACKAGE):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            nodes = self.controls(package)
            if all(label.casefold() in nodes for label in expected):
                if answer is None or any(answer.fullmatch(text) for text in nodes):
                    return nodes
            time.sleep(.3)
        # Do not log the UI hierarchy or the contents of another app.
        raise RuntimeError("Missing Ask Forma " + ("model answer" if answer else ", ".join(expected)))

    def tap(self, nodes, label):
        bounds = nodes[label.casefold()].get("bounds")
        x1, y1, x2, y2 = map(int, re.findall(r"-?\d+", bounds))
        self.shell("input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))

    def summon(self, *expected):
        self.send({"action": "key", "key": "ASK"})
        return self.screen("Ask Forma", CLOSE, *expected)

    def dismiss(self, nodes, package):
        self.tap(nodes, CLOSE)
        if not self.focused(package):
            raise RuntimeError("Closing Ask Forma did not restore the source app")

    def identify(self, package, label):
        choices = self.summon(QUESTION)
        self.capture("ask-over-" + label.lower())
        self.tap(choices, QUESTION)
        self.dismiss(self.screen(f"You're in {label}.", CLOSE), package)
        print("PASS app identification and return from " + label, flush=True)

    def type_question(self, text, previous=None):
        self.tap(self.screen("android.widget.EditText"), "android.widget.EditText")
        self.send({"action": "text", "text": text})
        ready = self.screen("Ask", text)
        if previous and previous.casefold() in ready:
            raise RuntimeError("The previous action was visible while typing a correction")
        self.tap(ready, "Ask")

    def share(self, package, action, extra):
        self.shell("am", "start", "-W", "-n", "works.forma.ask/.Ask", "-a",
                   "android.intent.action." + action, "-t", "text/plain", "--es",
                   "android.intent.extra." + extra, "'Lunch moved to noon. Open Clock.'")
        nodes = self.screen("Lunch moved to noon. Open Clock.", "Summarize this text", CLOSE)
        if QUESTION.casefold() in nodes:
            raise RuntimeError("Inherited context from a previous app")
        if action == "SEND":
            self.capture("shared-text")
        self.dismiss(nodes, package)
        print("PASS isolated " + action + " text and return", flush=True)

    def second_app(self):
        # Stock package prefixes differ between Cuttlefish and Google APIs images.
        installed = self.shell("pm", "list", "packages").splitlines()
        for suffix, label in [("deskclock", "Clock"), ("calculator2", "Calculator"),
                              ("contacts", "Contacts"), ("calendar", "Calendar")]:
            for prefix in ("com.android.", "com.google.android."):
                package = prefix + suffix
                if b"package:" + package.encode() not in installed:
                    continue
                self.shell("am", "start", "-W", "-a", "android.intent.action.MAIN",
                           "-c", "android.intent.category.LAUNCHER", "-p", package)
                if self.focused(package, 5):
                    return package, label
        raise RuntimeError("No second stock app could be opened")

    def exercise(self, live):
        self.shell("am", "start", "-W", "-a", "android.settings.SETTINGS")
        if not self.focused(SETTINGS):
            raise RuntimeError("Settings is unavailable")
        self.identify(SETTINGS, "Settings")
        self.tap(self.summon("Notification settings"), "Notification settings")
        original = "Open notifications for Settings"
        self.screen(original, CLOSE)
        self.capture("notification-proposal")
        self.type_question("Take me to Wi-Fi settings")
        corrected = self.screen("Open Wi-Fi settings", CLOSE)
        if original.casefold() in corrected:
            raise RuntimeError("The previous proposal was still actionable after a correction")
        self.type_question("Actually, Bluetooth", previous="Open Wi-Fi settings")
        corrected = self.screen("Open Bluetooth settings", CLOSE)
        if "open wi-fi settings" in corrected:
            raise RuntimeError("The shorter correction did not replace Wi-Fi")
        self.capture("corrected-destination")
        self.dismiss(corrected, SETTINGS)
        print("PASS replaced an app-specific shortcut with a different destination", flush=True)
        package, label = self.second_app()
        self.identify(package, label)
        self.share(package, "SEND", "TEXT")
        self.share(package, "PROCESS_TEXT", "PROCESS_TEXT")
        if live:
            self.summon(QUESTION)
            self.type_question("What is two plus three? Answer only with the numeral.")
            reply = self.screen(CLOSE, timeout=110, answer=re.compile(r"(5|five)\.?"))
            self.capture("model-answer")
            self.dismiss(reply, package)
            print("PASS local model answered on Android")

    def review_home(self):
        prompt = "Add a Tokyo clock to my Home screen"
        self.summon(QUESTION)
        self.type_question(prompt)
        action = "Review in Forma Home"
        self.tap(self.screen(action), action)
        form = self.screen("Request preview", "Cancel", prompt, package=HOME)
        if form[prompt.casefold()].get("class") != "android.widget.EditText":
            raise RuntimeError("The request was not editable")
        self.capture("home-draft", HOME)
        self.tap(form, "Cancel")
        home = self.screen("My day", "Edit Home", "Ask Forma", package=HOME)
        if self.shell("run-as", HOME, "sh", "-c", "'test ! -e files/ask && echo clean'") != b"clean":
            raise RuntimeError("Home submitted a request without confirmation")
        self.capture("home-controls", HOME)
        self.tap(home, "Ask Forma")
        self.dismiss(self.screen(QUESTION, CLOSE), HOME)
        self.tap(self.screen("Edit Home", package=HOME), "Edit Home")
        form = self.screen("Request preview", "Cancel", package=HOME)
        if prompt.casefold() in form:
            raise RuntimeError("The cancelled draft reappeared")
        self.tap(form, "Cancel")
        self.screen("My day", "Edit Home", package=HOME)
        print("PASS Home draft, cancellation and separate general assistant", flush=True)

    @contextmanager
    def install(self, apk, package):
        if self.shell("pm", "list", "packages", "-u", package):
            raise RuntimeError(package + " must be absent. Choose a fresh test guest.")
        subprocess.run([*self.adb, "install", "--no-incremental", "--user", "0", apk],
                       timeout=60, check=True)
        try:
            yield
        finally:
            subprocess.run([*self.adb, "uninstall", package], timeout=30, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--apk", type=Path, required=True)
    parser.add_argument("--home-apk", type=Path, help="Also test the optional Home handoff")
    parser.add_argument("--live", action="store_true", help="Also test the model listening on port 18085")
    parser.add_argument("--evidence", type=Path, help="New directory for screenshots on a synthetic guest only")
    args = parser.parse_args()
    listen.Guest(args.serial)  # Enforce the listener's disposable guest checks before installation.
    phone = Phone(args.serial)
    if args.evidence:
        args.evidence.mkdir()
        phone.evidence = args.evidence
    if phone.shell("am", "get-current-user") != b"0":
        raise RuntimeError("Select the owner profile")
    if re.search(rb"(?m)^\s*KeyguardServiceDelegate\s+showing=true\s*$",
                 phone.shell("dumpsys", "window", "policy")):
        raise RuntimeError("Unlock the guest before testing")

    with ExitStack() as stack:
        stack.enter_context(phone.install(args.apk, listen.PACKAGE))
        if args.home_apk:
            stack.enter_context(phone.install(args.home_apk, HOME))
        command = [sys.executable, "-B", HERE / "listen.py", "--serial", args.serial]
        with subprocess.Popen(command) as listener:
            try:
                phone.exercise(args.live)
                if args.home_apk:
                    phone.review_home()
            finally:
                listener.terminate()


if __name__ == "__main__":
    main()
