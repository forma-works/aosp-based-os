"""Relay requests from the Ask Forma test APK to a local, tool-free router."""
import argparse
import json
import subprocess
import sys
import time
import uuid

PACKAGE = "works.forma.ask"
MAX_BYTES = 256 * 1024
SETTINGS = {"wifi", "bluetooth", "display", "sound", "battery", "notifications", "storage", "main"}
ERROR = {"kind": "error", "text": "I couldn't get a reply. Please try again.", "target": ""}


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
        if not isinstance(turn, dict) or turn.keys() != {"user", "answer"}:
            raise ValueError("Invalid history")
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
        if not virtual or prop("sys.boot_completed") != b"1" or prop("ro.product.cpu.abi") != b"x86_64":
            raise ValueError("Choose a booted x86_64 emulator or Cuttlefish guest")
        self.adb.extend(["run-as", PACKAGE])
        self.seen = set()

    def shell(self, *args, data=b"", check=True):
        return subprocess.run([*self.adb, *args], input=data, capture_output=True,
                              check=check, timeout=10).stdout

    def pending(self):
        return self.shell("head", "-c", str(MAX_BYTES + 1), "files/ask", check=False)

    def poll(self, route):
        raw = self.pending()
        if not raw:
            return
        ticket, request = parse_request(raw)
        if ticket in self.seen:
            return
        destination = "files/reply-" + ticket
        # A listener may have restarted while Android was collecting its reply.
        if self.shell("head", "-c", "1", destination, check=False) or self.pending() != raw:
            return
        self.seen.add(ticket)
        try:
            reply = route(request)
            validate_reply(reply, request)
        except Exception:
            # Never print an inference exception, which may contain the user's text.
            print("Ask Forma could not generate a reply", file=sys.stderr)
            reply = ERROR
        payload = ticket + "\n" + json.dumps(reply, ensure_ascii=False, separators=(",", ":"))
        temporary = "files/" + uuid.uuid4().hex
        try:
            self.shell("tee", temporary, data=payload.encode("utf-8"))
            # Cancellation, closure or a new turn invalidates the first request.
            # Android independently checks the UUID when consuming the file.
            if self.pending() == raw:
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
