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


def exercise(serial, evidence, work):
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

    def snapshot(name, expected, *labels):
        dump = shell("dumpsys", "activity", "top")
        match = re.search(r"ReadingState (\d+) (\d+) (\d+) (\d+)", dump)
        require(match, "Missing Android state for " + name)
        actual = tuple(map(int, match.groups()))
        record(f"{name} {actual}")
        require(all(a == e if e is not None else a > 0 for a, e in zip(actual, expected)),
                f"{name} expected {expected}, got {actual}")
        # ADB -T has no controlling terminal. Never reuse an earlier UI tree.
        path = remote + ".xml"
        shell("rm", "-f", path)
        shell("uiautomator", "dump", path)
        root = ElementTree.fromstring(shell("cat", path))
        nodes = {n.get("text"): n for n in root.iter("node") if n.get("package") == PACKAGE}
        (evidence / (name + ".png")).write_bytes(run(*adb, "exec-out", "screencap", "-p").stdout)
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
    try:
        deploy(cache, work, adb, remote)
        record("Runner " + sha256((work / "runner").read_bytes()).hexdigest())
        run(*adb, "install", apk)
        installed = True
        edit("twenty.luau", "20")
        _, controls = snapshot("initial", (0, 0, 0, 20), "Idle", "Saved")
        tap(controls, "Start")
        _, controls = snapshot("pending", (1, 20, 0, 20), "Pending: 20 min")
        tap(controls, "Allow")
        active, controls = snapshot("active", (1, 0, None, 20), "Active: 20 min")
        edit("thirty.luau", "30")
        _, controls = snapshot("edited", (1, 0, active[2], 30), "Active: 20 min", "Saved")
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
        record("PASS")
    finally:
        run(*adb, "shell", "rm", "-f", remote, remote + ".xml", check=False)
        if installed:
            run(*adb, "uninstall", PACKAGE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        try:
            exercise(args.serial, args.evidence, Path(work))
        except subprocess.CalledProcessError as error:
            print(error.stdout, error.stderr, file=sys.stderr)
            raise
