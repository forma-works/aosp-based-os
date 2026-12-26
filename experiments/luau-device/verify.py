#!/usr/bin/env python3
"""Run trusted fixtures on one x86_64 Android development guest."""
import argparse
import hashlib
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parent
REV = "658989e5a686c2983fc47bbf28c20a4733aef232"


def run(*args, data=None, timeout=30, check=True):
    return subprocess.run(args, input=data, capture_output=True, check=check, timeout=timeout)


def prepare(work):
    src = work / "luau"
    lib = work / "build"
    ndk = Path(os.environ["ANDROID_NDK_HOME"]).resolve()
    if not src.exists():
        run("git", "init", "-q", src)
        run("git", "-C", src, "fetch", "--depth=1", "https://github.com/luau-lang/luau.git", REV, timeout=180)
        run("git", "-C", src, "checkout", "--detach", REV)
    if run("git", "-C", src, "rev-parse", "HEAD").stdout.decode().strip() != REV:
        raise SystemExit("Unexpected Luau revision. Use a fresh cache.")
    run("cmake", "-S", src, "-B", lib,
        f"-DCMAKE_TOOLCHAIN_FILE={ndk}/build/cmake/android.toolchain.cmake",
        "-DANDROID_ABI=x86_64", "-DANDROID_PLATFORM=android-28", "-DLUAU_BUILD_TESTS=OFF",
        "-DLUAU_BUILD_CLI=OFF", "-DCMAKE_BUILD_TYPE=Release", timeout=120)
    run("cmake", "--build", lib, "--target", "Luau.Compiler", "Luau.VM", "-j6", timeout=900)
    compiler = ndk / "toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android28-clang++"
    flags = [compiler, "-std=c++17", "-O1", *[f"-I{src}/{part}/include" for part in ("Compiler", "Common", "VM")]]
    return flags, lib


def exercise(work, out, serial, runs):
    adb = ["adb", "-s", serial]
    shell = [*adb, "shell", "-T"]
    def prop(name):
        return run(*shell, "getprop", name).stdout.rstrip(b"\r\n")

    if prop("sys.boot_completed") != b"1" or prop("ro.product.cpu.abi") != b"x86_64":
        raise SystemExit("Select a booted x86_64 Android guest.")
    expected = prop("ro.product.model")
    if not expected:
        raise SystemExit("Missing model reference")
    print("Guest:", prop("ro.build.fingerprint").decode(), expected.decode(), flush=True)
    flags, lib = prepare(work)
    host = out / "host.o"
    run(*flags, "-c", ROOT / "main.cpp", "-o", host)
    remote = "/data/local/tmp/forma-" + uuid.uuid4().hex
    binary = out / "probe"
    operation = out / "device.cpp"
    src = (ROOT / "device.cpp").read_text()
    fixture = (ROOT / "model.luau").read_bytes()
    def require(ok, message):
        if not ok:
            raise RuntimeError(message)

    def cycle(source, broken=False):
        operation.write_text(source)
        t0 = time.perf_counter()
        run(*flags, operation, host, "-static-libstdc++", "-Wl,--strip-all", "-Wl,--start-group",
            *[lib / f"libLuau.{part}.a" for part in ("Compiler", "Ast", "Bytecode", "Common", "VM")],
            "-Wl,--end-group", "-o", binary)
        t1 = time.perf_counter()
        run(*adb, "push", binary, remote)
        run(*shell, "chmod", "700", remote)
        digest = run(*shell, "sha256sum", remote).stdout.split()[0]
        require(digest == hashlib.sha256(binary.read_bytes()).hexdigest().encode(), "Stale guest binary")
        t2 = time.perf_counter()
        result = run(*shell, remote, data=fixture, timeout=5).stdout
        if broken:
            require(result == b"FAULT" and result != expected, "Negative control failed")
        else:
            require(result == expected, f"Expected {expected!r}, got {result!r}")
        t3 = time.perf_counter()
        return (t1-t0, t2-t1, t3-t2, t3-t0)

    try:
        bad = src.replace("(ctx), value);", '(ctx), "FAULT");')
        require(bad != src, "Update the temporary fault injection for this binding")
        cycle(bad, broken=True)
        cycle(src)
        print("Detected wrong model, then verified corrected model.", flush=True)
        for code, error in [(b"return device.model(1)", b"no arguments"),
                            (b"return )", b"Expected"), (b"return 10", b"string result")]:
            r = run(*shell, remote, data=code, check=False, timeout=5)
            require(r.returncode == 1 and error in r.stderr, f"Unexpected rejection: {r!r}")
        print("Rejected extra argument, invalid syntax and wrong return type.", flush=True)
        rows = []
        scripts = []
        for i in range(runs):
            cycle(bad, broken=True)
            rows.append(cycle(src))
            code = b'return "Model: " .. device.model()' if i % 2 else fixture
            target = b"Model: " + expected if i % 2 else expected
            start = time.perf_counter()
            require(run(*shell, remote, data=code, timeout=5).stdout == target, "Script mismatch")
            scripts.append(time.perf_counter()-start)
        print(f"{runs} warm trials, milliseconds (median / maximum)")
        for name, times in zip(("build", "deploy+digest", "verify", "native total", "script"),
                               [*zip(*rows), scripts]):
            print(f"{name}: {statistics.median(times)*1000:.2f} / {max(times)*1000:.2f}")
    finally:
        run(*shell, "rm", "-f", remote, check=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/forma-luau-device")
    parser.add_argument("--runs", type=int, default=10)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    args.cache.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory() as out:
            exercise(args.cache.resolve(), Path(out), args.serial, args.runs)
    except subprocess.CalledProcessError as e:
        print(e.stdout.decode(errors="replace")[-1000:])
        print(e.stderr.decode(errors="replace")[-2000:])
        raise
