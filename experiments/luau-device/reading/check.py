"""Drive one disposable Android guest. Only the two reviewed revisions run as shell."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import uuid
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "eval"))
from guest import deploy, run

PACKAGE = "works.forma.reading"
ACTIVITY = PACKAGE + "/.Board"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(serial, evidence, work, capture=False, rotate=False):
    adb = ["adb", "-s", serial]
    remote = "/data/local/tmp/reading-" + uuid.uuid4().hex

    def shell(*args, **kwargs):
        return run(*adb, "shell", "-T", *args, **kwargs).stdout.decode().strip()

    def prop(name):
        return shell("getprop", name)

    virtual = prop("ro.kernel.qemu") == "1" or prop("ro.product.device").startswith(
        ("vsoc_", "aosp_cf_", "cf_"))
    require(virtual and prop("sys.boot_completed") == "1" and prop("ro.product.cpu.abi") == "x86_64",
            "Select a booted x86_64 Android emulator or Cuttlefish guest")
    require("package:" + PACKAGE not in shell("pm", "list", "packages", PACKAGE),
            "Existing lab installation. Select a clean guest.")
    evidence.mkdir(parents=True, exist_ok=False)

    def record(line):
        print(line, flush=True)
        with (evidence / "trace.txt").open("a") as log:
            print(line, file=log)

    def launch(*extra):
        shell("am", "start", "-W", "-n", ACTIVITY, *extra)

    def snapshot(name, expected, *labels, rotation=None):
        # Wait only for our foreground window and requested orientation. Once visible,
        # a wrong value or missing control is a failure, even if a retry would pass.
        path = remote + ".xml"
        until = time.monotonic() + 20
        while True:
            shell("rm", "-f", path)
            shell("uiautomator", "dump", path, check=False)
            raw = shell("cat", path, check=False)
            root = ElementTree.fromstring(raw) if raw else ElementTree.Element("empty")
            nodes = {n.get("text"): n for n in root.iter("node") if n.get("package") == PACKAGE}
            if nodes and (rotation is None or root.get("rotation") == rotation):
                break
            packages = sorted(set(n.get("package", "") for n in root.iter("node")))
            record(f"waiting {name} visible={packages} rotation={root.get('rotation')}")
            if time.monotonic() >= until:
                (evidence / (name + ".png")).write_bytes(run(*adb, "exec-out", "screencap", "-p").stdout)
                raise RuntimeError(f"No foreground Reading screen for {name}")
        (evidence / (name + ".png")).write_bytes(run(*adb, "exec-out", "screencap", "-p").stdout)
        dump = shell("dumpsys", "activity", "top")
        match = re.search(r"ReadingState (\d+) (\d+) (\d+) (\d+)", dump)
        require(match, "Missing Android state for " + name)
        actual = tuple(map(int, match.groups()))
        record(f"{name} {actual}")
        require(all(a == e if e is not None else a > 0 for a, e in zip(actual, expected)),
                f"{name} expected {expected}, got {actual}")
        for label in (*labels, f"Next: {actual[3]} min"):
            require(label in nodes, f"{name} missing {label}, saw {list(nodes)}")
        return actual, nodes

    def tap(controls, name):
        node = controls[name]
        require(node.get("enabled") == "true", name + " disabled")
        x, y, right, bottom = map(int, re.findall(r"\d+", node.get("bounds")))
        shell("input", "tap", str((x + right) // 2), str((y + bottom) // 2))

    def edit(file, expected):
        source = (HERE / file).read_bytes()
        started = time.monotonic()
        result = run(*adb, "shell", "-T", remote, data=source, timeout=5).stdout
        require(result == expected.encode(), f"Unexpected Luau result for {file}")
        launch("--es", "minutes", result.decode())
        record(f"{file} {sha256(source).hexdigest()} reload_ms={(time.monotonic()-started)*1000:.1f}")

    record(prop("ro.build.fingerprint"))
    apk = work / "reading.apk"
    subprocess.run(["bash", HERE / "build.sh", work], check=True)
    record("APK " + sha256(apk.read_bytes()).hexdigest())
    cache = Path.home() / ".cache/forma-luau-device"
    cache.mkdir(parents=True, exist_ok=True)
    installed = False
    recorder = None
    recording = remote + ".mp4"
    def finish_recording():
        nonlocal recorder
        if recorder is None:
            return
        if recorder.poll() is None:
            pid = shell("cat", remote + ".pid")
            require(pid.isdecimal(), "Missing recorder process ID")
            run(*adb, "shell", "kill", "-2", pid, check=False)
        try:
            _, errors = recorder.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            recorder.kill()
            recorder.wait()
            raise
        finally:
            recorder = None
        if errors:
            print(errors.decode(errors="replace")[-500:])
        run(*adb, "pull", recording, evidence / "reading.mp4")
        require((evidence / "reading.mp4").stat().st_size > 10000, "Empty screen recording")

    try:
        deploy(cache, work, adb, remote)
        record("Runner " + sha256((work / "runner").read_bytes()).hexdigest())
        run(*adb, "install", apk)
        installed = True
        edit("twenty.luau", "20")
        _, controls = snapshot("initial", (0, 0, 0, 20), "Idle", "Saved")
        if capture:
            recorder = subprocess.Popen(
                [*adb, "shell", "-T", f"echo $$ > {remote}.pid; exec screenrecord "
                 f"--size 720x1600 --bit-rate 4000000 --time-limit 150 {recording}"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            time.sleep(2)  # Leave a lead-in for the recording only.
        tap(controls, "Start")
        _, controls = snapshot("pending", (1, 20, 0, 20), "Pending: 20 min")
        tap(controls, "Allow")
        active, controls = snapshot("active", (1, 0, None, 20), "Active: 20 min")
        edit("thirty.luau", "30")
        _, controls = snapshot("edited", (1, 0, active[2], 30), "Active: 20 min", "Saved")
        if rotate:
            # Exercise Activity recreation on a disposable emulator with rotation initially unlocked.
            require(shell("wm", "user-rotation").startswith("free"), "Expected free device rotation")
            try:
                for orientation in ("1", "0"):
                    shell("wm", "user-rotation", "lock", orientation)
                    _, controls = snapshot("rotate" + orientation, (1, 0, active[2], 30),
                                           "Active: 20 min", rotation=orientation)
            finally:
                shell("wm", "user-rotation", "free")
        launch("--es", "minutes", "121")
        _, controls = snapshot("invalid", (1, 0, active[2], 30), "Invalid edit")
        tap(controls, "Stop")
        _, controls = snapshot("stopped", (1, 0, 0, 30), "Idle")
        tap(controls, "Start")
        _, controls = snapshot("second", (2, 30, 0, 30), "Pending: 30 min")
        tap(controls, "Stop")
        _, controls = snapshot("cancelled", (2, 0, 0, 30), "Idle")
        tap(controls, "Start")
        _, controls = snapshot("third", (3, 30, 0, 30), "Pending: 30 min")
        tap(controls, "Late reply")
        _, controls = snapshot("late", (3, 30, 0, 30), "Pending: 30 min")
        tap(controls, "Deny")
        _, controls = snapshot("denied", (3, 0, 0, 30), "Idle", "Request denied")
        shell("am", "force-stop", PACKAGE)
        launch()
        _, controls = snapshot("restored", (0, 0, 0, 30), "Idle")
        tap(controls, "Undo edit")
        snapshot("undo", (0, 0, 0, 20), "Idle", "Restored")
        if capture:
            time.sleep(1)
            finish_recording()
        # Sweep boundaries and realistic short and long reading sessions on the same APK.
        for minutes in (1, 5, 10, 15, 25, 45, 60, 90, 119, 120):
            launch("--es", "minutes", str(minutes))
            _, controls = snapshot("duration-" + str(minutes), (0, 0, 0, minutes), "Idle", "Saved")
        for value in ("0", "001", "1200", "ten"):
            launch("--es", "minutes", value)
            _, controls = snapshot("reject-" + value, (0, 0, 0, 120), "Idle", "Invalid edit")
        tap(controls, "Start")
        _, controls = snapshot("limit", (1, 120, 0, 120), "Pending: 120 min")
        edit("twenty.luau", "20")
        _, controls = snapshot("pending-edit", (1, 120, 0, 20), "Pending: 120 min", "Saved")
        tap(controls, "Allow")
        snapshot("pending-confirmed", (1, 0, None, 20), "Active: 120 min")
        shell("am", "force-stop", PACKAGE)
        launch()
        snapshot("cold", (0, 0, 0, 20), "Idle")
        record("PASS")
    finally:
        if recorder is not None:
            try:
                finish_recording()
            except Exception as error:
                print("Recording cleanup:", error, file=sys.stderr)
        run(*adb, "shell", "rm", "-f", remote, remote + ".xml", recording, remote + ".pid", check=False)
        if installed:
            run(*adb, "uninstall", PACKAGE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--record", action="store_true", help="Record this synthetic screen only on a clean emulator")
    parser.add_argument("--rotate", action="store_true", help="Check configuration changes on a disposable emulator")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        try:
            exercise(args.serial, args.evidence, Path(work), args.record, args.rotate)
        except subprocess.CalledProcessError as error:
            print(error.stdout, error.stderr, file=sys.stderr)
            raise
