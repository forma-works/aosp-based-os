---
layout: guide
title: Reading the Android device model
permalink: /device-model/
nav_order: 38
nav_title: First operation
---

# Reading the Android device model

What does it take for a line of Luau to reach Android? Start with a question the phone can answer for itself.

~~~lua
return device.model()
~~~

On the Android 17 virtual phone we tested, this returned **Cuttlefish x86_64 phone 64-bit only**. A separate Android command read the same value. On a different build the answer can change without any change to the script.

**Where this works.** The operation runs in a small test executable on Android. It is the first verified example in this guide. Settings and SystemUI do not yet host it. A script in the test runner has no button or screen to update.

## Follow one call

1. The developer runs a fixture, a short script with a known result. ADB sends its source to the executable on the guest.
2. The **host** starts Luau, registers the device table and runs the script. Here the host is an Android process. The Linux build machine only drives the test.
3. The **binding** is the C++ function behind the Luau name. It accepts no arguments and reads one Android property, `ro.product.model`. The script cannot supply a different property name.
4. The **test runner** compares the returned bytes with the output of `adb shell getprop ro.product.model`. If the two disagree, the run fails even if the script completed successfully.

## Change the presentation

~~~lua
local name = device.model()
return "Model: " .. name
~~~

The label belongs in Luau. The binding only supplies the value. The same operation can serve a support screen, a setup guide or an About page without adding a separate native operation for each one.

| Contract | Behavior |
| --- | --- |
| Input | No arguments. Passing one raises a Luau error. |
| Result | A nonempty string from the running Android build. Many devices may share it. |
| Missing or empty property | Raises `model unavailable`. Use `pcall(device.model)` to offer a fallback. |
| Side effects | No writes, permission prompts or network calls. The device table is read-only. |

Use the model for display. It cannot identify an individual phone, prove a device is trusted or tell you which operations it supports.

## Try it on Cuttlefish

Use a booted x86_64 Android development guest, Linux x86_64, Python 3, Git, CMake, ADB and Android NDK r27d. Set `ANDROID_NDK_HOME` to the extracted NDK directory. From the product repository root, find the device serial and substitute it below.

~~~sh
adb devices
python3 experiments/luau-device/verify.py --serial 127.0.0.1:6520
~~~

The first run fetches a pinned [Luau revision](https://github.com/luau-lang/luau/tree/658989e5a686c2983fc47bbf28c20a4733aef232) and cross-compiles its libraries. Later runs reuse the build cache. Use `--runs 1` for a quick check. Each run removes its temporary guest executable.

The runner expects the raw model in [model.luau](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/model.luau). It also exercises the label example on alternating trials. If you change the expected output, update the corresponding check in [verify.py](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/verify.py).

**Trusted fixtures only.** This process runs as the ADB shell user. Each script starts in a fresh Luau VM. The runner has a five-second command timeout, but the prototype lacks production CPU and memory isolation. Keep untrusted scripts out of it.

## How we caught a broken binding

The runner changes a temporary copy of [device.cpp](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/device.cpp) to return a deliberately wrong value. It checks that this exact fault reaches Luau and differs from Android. Then it rebuilds the correct source, pushes the executable, verifies its digest on the guest and repeats the same assertion. A stale deployment, an extra argument, invalid syntax and a non-string script result each have explicit checks.

The fault stays in the test directory. [main.cpp](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/main.cpp) owns the lifecycle of the Luau VM and translates errors into process failures. These two files separate the reusable host from the operation being changed.

## How long does a change take?

On December 26, 2026 we ran ten warm trials on Android 17 Cuttlefish, build 17174557, with the x86_64 userdebug image and an N2 host with 16 vCPUs. The test used the Android NDK r27d compiler. Removing unused symbol information at link time reduced the median native cycle from 418 ms to 323 ms in two consecutive batches.

| Timed work in the second batch | Median | Slowest |
| --- | ---: | ---: |
| Compile the operation and link the runner | 44 ms | 48 ms |
| Push, set executable permissions and verify the digest | 232 ms | 235 ms |
| Run the script and check the returned value | 46 ms | 47 ms |
| **Native edit to verdict** | **323 ms** | **328 ms** |
| **Script change alone** | **47 ms** | **48 ms** |

The native clock starts after writing the corrected source and ends after the assertion. Each total is timed per trial. The script-only row uses the installed executable and skips the build and push. Neither path rebuilds Android.

The measurements exclude initial setup, the deliberate fault run, model inference, browser interaction and boot. They tell us how fast we can test a small operation inside Android. In the next chapter we change a label in a test app and check the screen. [Changing a Settings button](../luau/#first-experiment-in-settings) remains a separate experiment.

[Previous · Developing capabilities](../self-improvement/) · [Next · Verifying a visible change](../visible-change/)
