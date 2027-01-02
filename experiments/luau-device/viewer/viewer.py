"""Private viewer for one disposable Android guest behind a local SSH tunnel."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import re
import shlex
import shutil
import struct
import subprocess
import threading

try:
    from PIL import Image
except ImportError:
    Image = None

INDEX = Path(__file__).with_name("index.html")
CONVERT = shutil.which("magick") or shutil.which("convert")
KEYS = {"BACK", "HOME", "APP_SWITCH", "ENTER", "DEL", "WAKEUP"}
LOCAL = re.compile(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::[0-9]{1,5})?")
PREVIEW = re.compile(r"8080-[a-z0-9-]+(?:\.cs-[a-z0-9-]+)?\.cloudshell\.dev(?::443)?")
FOCUS = re.compile(
    rb"mCurrentFocus=Window\{[a-fA-F0-9]+ u0 "
    rb"([a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+)/[.a-zA-Z0-9_$]+\}"
)


class AskUnavailable(Exception):
    """Android could not launch the separate Ask Forma APK."""


def foreground_package(focus):
    """Use a user-0 activity component only. Ignore window titles and other profiles."""
    match = FOCUS.fullmatch(focus.strip())
    if not match or len(match[1]) > 255 or match[1] == b"com.android.systemui":
        return None
    return match[1].decode("ascii")


def input_command(event, size):
    """Return one remote shell command. Only text needs shell escaping."""
    if not isinstance(event, dict):
        raise ValueError
    action = event.get("action")
    if action == "key" and event.get("key") == "FORMA":
        return "am start -n works.forma.home/.Home"
    if action == "key" and isinstance(event.get("key"), str) and event["key"] in KEYS:
        return "input keyevent KEYCODE_" + event["key"]
    if action == "text":
        text = event.get("text")
        if not isinstance(text, str) or not re.fullmatch(r"[ -~]{1,240}", text):
            raise ValueError
        # The Android input utility treats literal %s as a space. Split there
        # before quoting so that all punctuation and spaces survive unchanged.
        parts = re.split(r"(?<=%)(?=s)", text)
        return " && ".join("input text " + shlex.quote(part) for part in parts)
    if action not in ("tap", "swipe"):
        raise ValueError

    def pixel(name, extent):
        value = event.get(name)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ValueError
        return min(int(value * extent), extent - 1)

    width, height = size
    x, y = pixel("x", width), pixel("y", height)
    if action == "tap":
        return f"input tap {x} {y}"
    end_x, end_y = pixel("endX", width), pixel("endY", height)
    duration = event.get("duration", 300)
    if type(duration) is not int or not 1 <= duration <= 2000:
        raise ValueError
    return f"input swipe {x} {y} {end_x} {end_y} {duration}"


def compress(png):
    try:
        if Image:
            with Image.open(io.BytesIO(png)) as image:
                image.thumbnail((1280, 1280))
                buf = io.BytesIO()
                image.convert("RGB").save(buf, "JPEG", quality=82)
                return "image/jpeg", buf.getvalue()
        if CONVERT:
            data = subprocess.run([CONVERT, "png:-", "-resize", "1280x1280>", "-quality", "82",
                                   "jpeg:-"], input=png, capture_output=True, timeout=4, check=True)
            return "image/jpeg", data.stdout
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return "image/png", png


class Guest:
    def __init__(self, serial):
        self.adb = ["adb", "-s", serial]
        self.inputs = threading.Lock()
        self.captures = threading.Lock()
        device = self.run("shell", "getprop", "ro.product.device").strip()
        if not (device.startswith((b"vsoc_", b"cf_", b"aosp_cf_"))
                or self.run("shell", "getprop", "ro.kernel.qemu").strip() == b"1"):
            raise ValueError("Select a disposable Cuttlefish guest or emulator")
        sizes = re.findall(rb"(\d+)x(\d+)", self.run("shell", "wm", "size"))
        if not sizes:
            raise ValueError("Guest has no active display")
        self.size = tuple(map(int, sizes[-1]))

    def run(self, *args):
        return subprocess.run([*self.adb, *args], stdin=subprocess.DEVNULL, capture_output=True,
                              check=True, timeout=10).stdout

    def screen(self):
        with self.captures:
            png = self.run("exec-out", "screencap", "-p")
            if len(png) < 24 or not png.startswith(b"\x89PNG\r\n\x1a\n"):
                raise OSError("Missing screenshot")
            # screencap reflects display rotation. Use dimensions before resizing.
            self.size = struct.unpack(">II", png[16:24])
            return compress(png)

    def send(self, event):
        with self.inputs:
            if isinstance(event, dict) and event.get("action") == "key" and event.get("key") == "ASK":
                self.ask()
                return
            self.run("shell", "-T", input_command(event, self.size))

    def ask(self):
        # Sample focus only when the tester invokes Ask. Never accept a package
        # from the browser or pass the window dump to the assistant.
        focus = self.run("shell", "-T", "dumpsys window | grep -m 1 'mCurrentFocus=' || true")
        package = foreground_package(focus)
        if package == "works.forma.ask":
            return  # Keep the current conversation and its original app.
        command = "am start -W -n works.forma.ask/.Ask"
        if package:
            command += " --es origin " + package
        try:
            result = self.run("shell", "-T", command)
        except subprocess.CalledProcessError as error:
            raise AskUnavailable from error
        # Some am versions return exit code zero even for an unknown activity.
        if b"Status: ok" not in result.splitlines():
            raise AskUnavailable


def allowed(headers, navigation=False):
    """Prevent other pages from probing or controlling the loopback guest."""
    host = headers.get("Host", "").lower()
    if not (LOCAL.fullmatch(host) or PREVIEW.fullmatch(host)):
        return False
    if navigation and headers.get("Sec-Fetch-Mode") == "navigate":
        return True
    if headers.get("Sec-Fetch-Site") not in (None, "none", "same-origin"):
        return False
    origin = headers.get("Origin")
    if origin is None:
        return True
    scheme, _, source = origin.lower().partition("://")
    if LOCAL.fullmatch(source) and scheme in ("http", "https"):
        return source == host
    # Web Preview may replace Host with the loopback upstream address.
    return bool(scheme == "https" and PREVIEW.fullmatch(source)
                and (source == host or LOCAL.fullmatch(host)))


class Viewer(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, mime, body):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data: blob:; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def error(self, code, message):
        self.reply(code, "application/json", json.dumps({"ok": False, "error": message}).encode())

    def do_GET(self):
        path = self.path.partition("?")[0]
        if not allowed(self.headers, navigation=path == "/"):
            return self.error(403, "Use the private viewer link")
        try:
            if path == "/health":
                return self.reply(200, "text/plain", b"forma-viewer")
            if path == "/":
                return self.reply(200, "text/html; charset=utf-8", INDEX.read_bytes())
            if path == "/screen":
                return self.reply(200, *self.server.guest.screen())
            self.error(404, "Unknown path")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (OSError, subprocess.SubprocessError):
            self.error(503, "Screen unavailable")

    def do_POST(self):
        if self.path != "/input":
            return self.error(404, "Unknown path")
        if not allowed(self.headers) or self.headers.get("X-Forma") != "1":
            return self.error(403, "Use the private viewer link")
        if self.headers.get_content_type() != "application/json":
            return self.error(415, "Expected JSON")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 4096 or "Transfer-Encoding" in self.headers:
                raise ValueError
            self.server.guest.send(json.loads(self.rfile.read(size).decode("utf-8")))
        except (TypeError, ValueError, RecursionError):
            return self.error(400, "Invalid input")
        except AskUnavailable:
            return self.error(409, "Ask Forma unavailable. Check the assistant APK on the guest.")
        except (OSError, subprocess.SubprocessError):
            return self.error(503, "Guest unavailable")
        self.reply(200, "application/json", b'{"ok":true}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True, help="Disposable guest from adb devices")
    args = parser.parse_args()
    guest = Guest(args.serial)
    with ThreadingHTTPServer(("127.0.0.1", 8080), Viewer) as server:
        server.guest = guest
        print("Forma viewer listening on http://127.0.0.1:8080/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
