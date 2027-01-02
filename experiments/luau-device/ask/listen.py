"""Relay requests from the Ask Forma test APK to a local, tool-free router."""
import argparse
import json
import re
import subprocess
import sys
import time
import uuid

PACKAGE = "works.forma.ask"
MAX_BYTES = 256 * 1024
SETTINGS = {"wifi", "bluetooth", "display", "sound", "battery", "notifications", "storage", "main"}
ERROR = {"kind": "error", "text": "I couldn't get a reply. Please try again.", "target": ""}
PROJECTION = ("dumpsys activity activities | grep -E "
              "'topResumedActivity=|Hist[[:space:]]+#|mVisibleRequested='")
ACTIVITY = re.compile(rb"ActivityRecord\{[a-fA-F0-9]+ u0 "
                      rb"([A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*)/"
                      rb"([A-Za-z0-9_.$]+) t\d+\}")


def tile_origin(projection):
    """A one-shot label hint only. Never infer permissions or read app contents."""
    tops = re.findall(rb"(?m)^\s*topResumedActivity=([^\r\n]+)", projection)
    if len(tops) != 1:
        return ""
    top = ACTIVITY.fullmatch(tops[0].strip())
    if not top or top[1] != PACKAGE.encode() or top[2] not in (b".Ask", b"works.forma.ask.Ask"):
        return ""
    ask_visible = False
    candidates = set()
    entries = re.split(rb"(?m)^\s*\*?\s*Hist[ \t]+#\d+:\s*", projection)[1:]
    for entry in entries:
        identity = entry.split(b"\n", 1)[0].strip()
        flags = re.findall(rb"mVisibleRequested=(true|false)\s+mVisible=(true|false)\b", entry)
        if flags == [(b"false", b"false")]:
            continue
        # A profile change, transition or unfamiliar dump format is ambiguous.
        activity = ACTIVITY.fullmatch(identity)
        if not activity or flags != [(b"true", b"true")]:
            return ""
        if activity[1] == PACKAGE.encode():
            if identity != top[0] or ask_visible:
                return ""
            ask_visible = True
        elif activity[1] != b"com.android.systemui":
            candidates.add(activity[1])
    if not ask_visible or len(candidates) != 1:
        return ""
    package = candidates.pop()
    return package.decode("ascii") if len(package) <= 255 else ""


def field(value, limit, optional=False):
    if not isinstance(value, str) or len(value) > limit or (not optional and not value.strip()):
        raise ValueError("Invalid text field")
    value.encode("utf-8")  # JSON escapes can include unpaired surrogates.


def parse_request(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("Request too large")
    ticket, body = raw.decode("utf-8").split("\n", 1)
    if str(uuid.UUID(ticket)) != ticket:
        raise ValueError("Invalid request ID")
    request = json.loads(body)
    if not isinstance(request, dict):
        raise ValueError("Invalid request")
    request.setdefault("shared", "")
    if request.keys() != {"prompt", "app", "shared", "history", "apps"}:
        raise ValueError("Unexpected request fields")
    field(request["prompt"], 500)
    field(request["app"], 100, optional=True)
    field(request["shared"], 2000, optional=True)
    history, apps = request["history"], request["apps"]
    if not isinstance(history, list) or len(history) > 3 or not isinstance(apps, list) or len(apps) > 80:
        raise ValueError("Invalid context")
    for turn in history:
        if not isinstance(turn, dict) or turn.keys() not in (
                {"user", "answer"}, {"user", "answer", "proposal"}):
            raise ValueError("Invalid history")
        if "proposal" in turn and turn["proposal"] not in ("open", "settings", "notifications"):
            raise ValueError("Invalid correction context")
        field(turn["user"], 500)
        field(turn["answer"], 4000)
    for label in apps:
        field(label, 100)
    return ticket, request


def validate_reply(reply, request):
    if not isinstance(reply, dict) or reply.keys() != {"kind", "text", "target"}:
        raise ValueError("Invalid reply")
    field(reply["text"], 4000)
    field(reply["target"], 100, optional=True)
    current = [request["app"]] if request["app"] else []
    targets = {"answer": [""], "home": [""], "unsupported": [""], "settings": SETTINGS,
               "open": request["apps"], "app_info": current, "app_notifications": current}
    if reply["target"] not in targets.get(reply["kind"], ()):
        raise ValueError("Invalid target")


class Guest:
    def __init__(self, serial):
        self.adb = ["adb", "-s", serial, "shell", "-T"]

        def prop(key):
            return self.shell("getprop", key).strip()

        virtual = prop("ro.kernel.qemu") == b"1" or prop("ro.product.device").startswith(
            (b"vsoc_", b"aosp_cf_", b"cf_"))
        # Ask is Java-only. Apple silicon Android emulators run it without an x86 runner.
        if (not virtual or prop("sys.boot_completed") != b"1"
                or prop("ro.product.cpu.abi") not in (b"x86_64", b"arm64-v8a")):
            raise ValueError("Choose a booted x86_64 or arm64 Android emulator or Cuttlefish guest")
        self.android = self.adb.copy()
        self.adb.extend(["run-as", PACKAGE])
        self.seen = set()

    def shell(self, *args, data=b"", check=True):
        return subprocess.run([*self.adb, *args], input=data, capture_output=True,
                              check=check, timeout=10).stdout

    def pending(self):
        return self.shell("head", "-c", str(MAX_BYTES + 1), "files/ask", check=False)

    def origin_request(self):
        return self.shell("head", "-c", "37", "files/origin", check=False)

    def read_origin(self):
        try:
            data = subprocess.run([*self.android, PROJECTION], stdin=subprocess.DEVNULL,
                                  capture_output=True, check=True, timeout=3).stdout
            return {"package": tile_origin(data)}
        except (OSError, subprocess.SubprocessError):
            return {"package": ""}

    def poll(self, route):
        raw = self.pending()
        if raw:
            ticket, request = parse_request(raw)
            self.publish(ticket, raw, self.pending, lambda: self.answer(route, request))
            return
        # Only the native tile requests a context hint. Ordinary questions never
        # consult the activity stack, even when the caller supplied no app.
        raw = self.origin_request()
        if raw:
            ticket = raw.decode("ascii")
            if str(uuid.UUID(ticket)) != ticket:
                raise ValueError("Invalid origin ID")
            self.publish(ticket, raw, self.origin_request, self.read_origin)

    @staticmethod
    def answer(route, request):
        try:
            reply = route(request)
            validate_reply(reply, request)
            return reply
        except Exception:
            # Never print an inference exception, which may contain the user's text.
            print("Ask Forma could not generate a reply", file=sys.stderr)
            return ERROR

    def publish(self, ticket, raw, pending, produce):
        if ticket in self.seen:
            return
        destination = "files/reply-" + ticket
        # A listener may have restarted while Android was collecting its reply.
        if self.shell("head", "-c", "1", destination, check=False) or pending() != raw:
            return
        self.seen.add(ticket)
        reply = produce()
        payload = ticket + "\n" + json.dumps(reply, ensure_ascii=False, separators=(",", ":"))
        temporary = "files/" + uuid.uuid4().hex
        try:
            self.shell("tee", temporary, data=payload.encode("utf-8"))
            # Cancellation, closure or a new turn invalidates the first request.
            # Android independently checks the UUID when consuming the file.
            if pending() == raw:
                self.shell("mv", temporary, destination)
        finally:
            self.shell("rm", "-f", temporary, check=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    args = parser.parse_args()
    from router import route
    guest = Guest(args.serial)
    print("Ask Forma connected to the local router. Ctrl+C to stop.", flush=True)
    while True:
        try:
            guest.poll(route)
        except (ValueError, RecursionError, OSError, subprocess.SubprocessError):
            print("Unable to read or deliver an Ask Forma request", file=sys.stderr)
        time.sleep(0.5)


if __name__ == "__main__":
    main()
