#!/usr/bin/env python3
"""Preview UI resource edits on the running AOSP OS Cuttlefish guest."""

import argparse
import fcntl
import hashlib
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
import time
from xml.etree import ElementTree as ET


TARGETS = {
    # Package, resource directories, APK path, signing key, launch intent.
    "settings": ("com.android.settings", ("packages/apps/Settings/res",),
                 "system_ext/priv-app/Settings/Settings.apk", "platform",
                 "-a android.settings.SETTINGS"),
    "systemui": ("com.android.systemui", ("frameworks/base/packages/SystemUI/res",),
                 "system_ext/priv-app/SystemUI/SystemUI.apk", "platform", None),
    "launcher": ("com.android.launcher3", ("packages/apps/Launcher3/res",
                 "packages/apps/Launcher3/quickstep/res"),
                 "system_ext/priv-app/Launcher3QuickStep/Launcher3QuickStep.apk", "testkey",
                 "-a android.intent.action.MAIN -c android.intent.category.HOME"),
    "framework": ("android", ("frameworks/base/core/res/res",),
                  "system/framework/framework-res.apk", "platform", None),
}
FILE_TYPES = {"layout", "drawable", "color"}
VALUE_TYPES = {"color", "dimen", "string", "bool", "integer", "fraction", "style"}
LOCAL_REFERENCE = re.compile(r"^([@?])\+?(\w+/[\w.]+)$")
LOCAL_ATTRIBUTE = re.compile(r"^\?(\w+)$")
AUTO_NAMESPACE = "{http://schemas.android.com/apk/res-auto}"
ANDROID_NAMESPACE = "{http://schemas.android.com/apk/res/android}"


def run(*args, env=None):
    result = subprocess.run(
        args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=15, env=env,
    )
    if result.returncode:
        raise RuntimeError(result.stdout.strip() or f"{args[0]} exited {result.returncode}")
    return result.stdout.strip()


def resource_type(path):
    return path.parent.name.split("-", 1)[0]


def stamp(path):
    try:
        info = path.stat()
        return info.st_mtime_ns, info.st_ctime_ns, info.st_size
    except FileNotFoundError:
        return None


def values(data):
    root = ET.fromstring(data)
    if root.tag != "resources":
        raise ValueError("Expected a <resources> element")
    return {
        (element.get("type", element.tag), element.get("name")): element
        for element in root if element.get("name")
    }


def changed_values(original, edited):
    before = values(original)
    after = values(edited)
    if before.keys() - after.keys():
        raise ValueError("Removing or renaming resources requires a module build")
    result = ET.Element("resources")
    names = set()
    for (kind, name), element in after.items():
        previous = before.get((kind, name))
        element.tail = None
        if previous is not None:
            previous.tail = None
            if ET.tostring(previous) == ET.tostring(element):
                continue
        if kind not in VALUE_TYPES:
            raise ValueError(f"{kind}/{name} requires a module build")
        names.add(f"{kind}/{name}")
        result.append(element)
    return result, names


def qualify(value, package):
    if attribute := LOCAL_ATTRIBUTE.fullmatch(value):
        return f"?*{package}:attr/{attribute[1]}"
    return LOCAL_REFERENCE.sub(r"\1*" + package + r":\2", value)


def write_resource(root, destination, package):
    # Link local references to the installed app's existing resource IDs.
    target_namespace = "{http://schemas.android.com/apk/prv/res/" + package + "}"
    for element in root.iter():
        if root.tag == "resources" and element.tag == "style":
            parent = element.get("parent", element.get("name").rpartition(".")[0])
            if re.fullmatch(r"[\w.]+", parent):
                element.set("parent", f"@*{package}:style/{parent}")
            for item in element.findall("item"):
                name = item.get("name", "")
                if name and ":" not in name:
                    item.set("name", f"*{package}:{name}")
        for key, value in list(element.attrib.items()):
            if key.startswith(AUTO_NAMESPACE):
                del element.attrib[key]
                key = target_namespace + key.removeprefix(AUTO_NAMESPACE)
            element.set(key, qualify(value, package))
        if element.text:
            value = element.text.strip()
            qualified = qualify(value, package)
            if qualified != value:
                element.text = qualified
    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)


class UiPreview:
    def __init__(self, aosp, options):
        self.restart_systemui = options.restart_systemui
        self.target = options.target or options.package
        self.overlay = f"dev.aospos.{self.target}.preview"
        self.overlayable = options.overlayable
        host = aosp / "out/host/linux-x86/bin"
        product = aosp / "out/target/product/vsoc_x86_64_only"
        if options.target:
            self.package, directories, apk, key, self.launch_intent = TARGETS[options.target]
            self.apk = product / apk
            self.key = aosp / f"build/make/target/product/security/{key}.pk8"
        else:
            self.package = options.package
            self.launch_intent = None
            directories = options.resource_dir
            self.apk = options.apk.expanduser().resolve()
            self.key = options.key.expanduser().resolve()
        self.resources = [(aosp / Path(directory).expanduser()).resolve()
                          for directory in directories]
        self.adb = [host / "adb"]
        if options.serial:
            self.adb.extend(["-s", options.serial])
        self.aapt = host / "aapt2"
        self.signer = host / "apksigner"
        self.framework = product / "system/framework/framework-res.apk"
        self.cert = self.key.with_suffix(".x509.pem")
        java_bin = aosp / "prebuilts/jdk/jdk21/linux-x86/bin"
        self.signer_env = dict(os.environ, JAVA_HOME=str(java_bin.parent))
        self.signer_env["PATH"] = str(java_bin) + os.pathsep + os.environ["PATH"]

    def check_device(self):
        device = run(*self.adb, "shell", "getprop ro.product.name; "
                     "getprop ro.build.type; getprop sys.boot_completed")
        if device.splitlines() != ["aosp_os_cf", "userdebug", "1"]:
            raise RuntimeError("Start and unlock the aosp_os_cf userdebug Cuttlefish guest first.")

    def check_apk(self):
        paths = run(*self.adb, "shell", "pm", "path", self.package).splitlines()
        if len(paths) != 1 or not paths[0].startswith("package:"):
            raise RuntimeError(f"Expected a single APK for {self.package} on the guest.")
        device_hash = run(*self.adb, "shell", "sha256sum", paths[0][len("package:"):]).split()[0]
        with self.apk.open("rb") as apk:
            build_hash = hashlib.file_digest(apk, "sha256").hexdigest()
        if build_hash != device_hash:
            raise RuntimeError(f"Deploy the matching {self.package} build first. Local APK: {self.apk}")
        dump = run(self.aapt, "dump", "resources", self.apk)
        return set(re.findall(r"^\s+resource 0x[0-9a-f]+ (\S+)", dump, re.MULTILINE))

    def refresh(self):
        if self.restart_systemui:
            # SystemUI caches some resources. ActivityManager starts it again after exit.
            run(*self.adb, "shell",
                "pids=$(pidof com.android.systemui); "
                'if [ -n "$pids" ]; then su 0 kill -TERM $pids; fi')
        if not self.launch_intent:
            return
        run(*self.adb, "shell", "input keyevent KEYCODE_WAKEUP && wm dismiss-keyguard")
        output = run(*self.adb, "shell",
                     f"am force-stop {self.package} && am start -W {self.launch_intent} -p {self.package}")
        if "Status: ok" not in output:
            raise RuntimeError(output)

    def clear(self):
        if run(*self.adb, "shell", "pm", "list", "packages", self.overlay) == f"package:{self.overlay}":
            run(*self.adb, "uninstall", self.overlay)
            self.refresh()

    def apply(self, changed, baseline, available):
        with tempfile.TemporaryDirectory(prefix="settings-preview-") as directory:
            work = Path(directory)
            for path, data in changed.items():
                if data is None:
                    raise ValueError(f"{path.name} was removed. Deletions require a module build.")
                if resource_type(path) == "values":
                    root, names = changed_values(baseline[path], data)
                else:
                    root = ET.fromstring(data)
                    names = {f"{resource_type(path)}/{path.stem}"}
                missing = names - available
                if missing:
                    raise ValueError(f"Build the module to add {', '.join(sorted(missing))}")
                if names:
                    resource_dir = work / "res" / path.parent.name
                    name = path.name
                    if resource_type(path) == "values":
                        # Different source roots can use the same values filename.
                        name = f"preview_{self.resources.index(path.parent.parent)}_{name}"
                    destination = resource_dir / name
                    if destination.exists():
                        raise ValueError(f"Multiple edited files supply {path.parent.name}/{name}")
                    write_resource(root, destination, self.package)

            if not (work / "res").exists():
                self.clear()
                return

            manifest = work / "AndroidManifest.xml"
            root = ET.Element("manifest", package=self.overlay)
            overlay = ET.SubElement(root, "overlay", {
                ANDROID_NAMESPACE + "targetPackage": self.package,
                ANDROID_NAMESPACE + "isStatic": "false",
            })
            if self.overlayable:
                overlay.set(ANDROID_NAMESPACE + "targetName", self.overlayable)
            ET.SubElement(root, "application", {ANDROID_NAMESPACE + "hasCode": "false"})
            ET.ElementTree(root).write(manifest, encoding="utf-8", xml_declaration=True)
            compiled = work / "resources.zip"
            unsigned = work / "unsigned.apk"
            signed = work / "preview.apk"
            run(self.aapt, "compile", "--dir", work / "res", "-o", compiled)
            # Keep the overlay's package ID distinct from the target app's 0x7f.
            run(self.aapt, "link", "--package-id", "0x80", "--min-sdk-version", "29",
                "--target-sdk-version", "29", "--no-resource-deduping", "--no-resource-removal",
                "--no-auto-version", "--manifest", manifest, "-I", self.framework,
                *(["-I", self.apk] if self.apk != self.framework else []),
                "-o", unsigned, compiled)
            run(self.signer, "sign", "--key", self.key, "--cert", self.cert,
                "--out", signed, unsigned, env=self.signer_env)
            run(*self.adb, "install", "--no-incremental", "-r", signed)
            run(*self.adb, "shell", "cmd", "overlay", "enable", "--user", "current", self.overlay)
            listing = run(*self.adb, "shell", "cmd", "overlay", "list", "--user", "current", self.package)
            if f"[x] {self.overlay}" not in listing.splitlines():
                raise RuntimeError(f"{self.target} preview overlay did not enable:\n{listing}")
            self.refresh()

    def watch(self):
        baseline_apks = {apk: stamp(apk) for apk in {self.apk, self.framework}}
        available = self.check_apk()
        self.clear()
        paths = sorted(path for directory in self.resources for path in directory.glob("*/*.xml")
                       if resource_type(path) in FILE_TYPES | {"values"})
        if not paths:
            raise RuntimeError(f"No XML resources found for {self.target}")
        baseline = {path: path.read_bytes() for path in paths}
        previous = {path: stamp(path) for path in paths}
        changed = {}
        print(f"Watching {self.target} XML resources. Save an edit and look at Cuttlefish.",
              flush=True)
        try:
            while True:
                time.sleep(0.2)
                current = {path: stamp(path) for path in paths}
                updated = [path for path in paths if previous[path] != current[path]]
                previous = current
                if not updated:
                    continue
                started = time.monotonic()
                if any(stamp(apk) != original for apk, original in baseline_apks.items()):
                    raise RuntimeError("The base APK changed. Deploy the build and restart the preview.")
                try:
                    for path in updated:
                        try:
                            data = path.read_bytes()
                        except FileNotFoundError:
                            data = None
                        if data == baseline[path]:
                            changed.pop(path, None)
                        else:
                            changed[path] = data
                    self.apply(changed, baseline, available)
                    print(f"{self.target} preview applied in {time.monotonic() - started:.2f}s", flush=True)
                except (ET.ParseError, OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
                    print(f"Preview failed. Correct the edit and save again. {exc}", file=sys.stderr)
        finally:
            self.clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["watch", "clear"], nargs="?", default="watch")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--target", choices=TARGETS)
    target.add_argument("--package", help="preview another package by name")
    parser.add_argument("--resource-dir", type=Path, action="append",
                        help="resource directory, relative to AOSP or absolute (repeatable)")
    parser.add_argument("--apk", type=Path, help="built APK matching the installed package")
    parser.add_argument("--key", type=Path, help="matching .pk8 key with sibling .x509.pem certificate")
    parser.add_argument("--overlayable", help="target overlayable group when the package declares one")
    parser.add_argument("--restart-systemui", action="store_true",
                        help="restart SystemUI on save for resources it caches")
    parser.add_argument("--aosp", type=Path, default=Path.home() / "aosp")
    parser.add_argument("--serial", help="adb serial when multiple devices are connected")
    options = parser.parse_args()
    if options.restart_systemui and options.target != "systemui":
        parser.error("--restart-systemui requires --target systemui")
    custom = (options.resource_dir, options.apk, options.key)
    if options.package:
        if not re.fullmatch(r"[a-zA-Z][\w]*(?:\.[a-zA-Z][\w]*)*", options.package, re.ASCII):
            parser.error("invalid package name")
        if not all(custom):
            parser.error("--package requires --resource-dir, --apk and --key")
    elif any(custom):
        parser.error("--resource-dir, --apk and --key require --package")
    preview = UiPreview(options.aosp.expanduser().resolve(), options)
    cache = Path.home() / ".cache/aosp-ui-preview"
    try:
        cache.mkdir(parents=True, exist_ok=True)
        with (cache / f"{preview.package}.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError("Stop the running preview for this target first.") from None
            preview.check_device()
            if options.command == "clear":
                preview.clear()
            else:
                preview.watch()
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"UI preview: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
