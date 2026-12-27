---
layout: guide
title: Run Luau on Android
permalink: /device-model/
nav_order: 12
nav_title: Run a script
---

# Run Luau on Android

Use `experiments/luau-device/verify.py` to compile a standalone host, deploy it to a disposable guest and test a binding. You can use a stock x86_64 Cuttlefish guest. The test reads its actual model name.

## Try it on Cuttlefish

On Linux x86_64 install Python 3, Git, CMake, ADB and Android NDK r27d. Set `ANDROID_NDK_HOME` to the extracted NDK root. If you need a guest, follow [Work on AOSP](../platform/). Run from the product repository root. Replace the sample serial with the one listed for your test guest.

~~~sh
adb devices -l
export ANDROID_SERIAL=127.0.0.1:6520
adb shell getprop sys.boot_completed
adb shell getprop ro.product.cpu.abi
adb shell getprop ro.product.model
~~~

Expect `1`, `x86_64` and a nonempty model. Stop if the serial identifies a personal device. The host runs with ADB shell privileges. VM library restrictions and a command timeout do not provide production resource isolation.

~~~sh
python3 experiments/luau-device/verify.py --serial "$ANDROID_SERIAL" --runs 2
~~~

The first run fetches pinned Luau sources and builds the compiler and VM. Look for `Detected wrong model, then verified corrected model.` and `Rejected extra argument, invalid syntax and wrong return type.` Two trials exercise both the raw fixture and the formatted variant. The runner removes its temporary guest binary at exit.

## Follow one call

1. `model.luau` returns `device.model()`. Keep this fixture raw so the negative control still sees exactly `FAULT`.
2. `main.cpp` reads 1–16,384 bytes of source from stdin, creates a fresh VM, registers bindings and requests one string result. Standard output contains its bytes without a trailing newline.
3. `device.cpp` registers a read-only table. The function takes zero arguments and reads only `ro.product.model`. A missing or empty value raises `model unavailable`.
4. `verify.py` compares the result with an independent `getprop` read. Its temporary faulty build must fail that comparison before the corrected build can pass.

## Change the presentation

In `exercise()`, change the string prefix in the alternating `code` and `target` assignments together. For example, use the following script on odd trials and `b"Phone: " + expected` as the corresponding assertion. Rerun with `--runs 2`.

~~~lua
return "Phone: " .. device.model()
~~~

Formatting belongs in the script. Keep the native value usable by other callers. A model label cannot identify an individual phone.

## Diagnose a failure

| Symptom | Next check |
| --- | --- |
| Unexpected Luau revision | Pass `--cache "$(mktemp -d)"` to build in a fresh directory. |
| Stale guest binary | Check the serial, push output and free space in `/data/local/tmp`. Keep the digest comparison enabled. |
| Negative control failed | Check the temporary substitution against the current callback in `device.cpp`. The alternate build must emit exactly `FAULT`. |
| Script mismatch | Compare the prefix, case and trailing bytes with `target`. Run at least two trials. |

Next, [change a visible label](../visible-change/) or [add a binding](../extend/).
