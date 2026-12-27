---
layout: guide
title: Test a Reading edit on Android
nav_title: Reading lab
nav_order: 23
permalink: /reading-lab/
---

# Test a Reading edit on Android

Start a 20-minute session. Change the next one to 30 minutes. Look for **Active: 20 min** and **Next: 30 min** together. The original deadline must stay identical down to the millisecond.

The [lab](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/reading) installs a disposable Android activity with native buttons. It uses a simulated service so you can delay or deny a request on demand. The app requests no permissions. Notifications and caller rules stay untouched.

## Run without Android

From the repository root, use a JDK with Java 11 support. The assertions cover duration boundaries, repeated taps, expired replies, cancellation, undo and the exact expiry instant.

~~~sh
lab=experiments/luau-device/reading
classes=$(mktemp -d)
javac --release 11 -d "$classes" "$lab/Reading.java" "$lab/ReadingTest.java"
java -ea -cp "$classes" works.forma.reading.ReadingTest
~~~

Expect `Passed 14400 ordered duration pairs` and `Reading state checks passed`. Each pair covers an original duration and its replacement, both from 1 through 120. The test edits a pending request, allows it, undoes the edit while active, checks the millisecond before expiry and the expiry instant, then cancels and delivers a stale reply. These are deterministic state transitions using a supplied clock. Omitting `-ea` fails the run because it would disable assertions.

## Run on a disposable phone

Follow the [Luau runner setup](../device-model/). Use an unlocked x86_64 test guest with no existing `works.forma.reading` package. Set `ANDROID_NDK_HOME` to NDK r27d. The lab also needs JDK 21, zip and AOSP SDK prebuilts. With a standalone Android SDK, unset `SDK` and set `ANDROID_HOME` to an SDK with platform 35 and build tools 35.0.0.

~~~sh
export SDK="$HOME/aosp/prebuilts/sdk"
adb devices -l
# Select your disposable guest from the list.
export ANDROID_SERIAL=127.0.0.1:6520
lab=experiments/luau-device/reading
out=$(mktemp -d)
python3 -B "$lab/check.py" --serial "$ANDROID_SERIAL" --evidence "$out/run"
cat "$out/run/trace.txt"
~~~

The script checks the guest and the uploaded Luau binary, installs a temporary APK and removes both at the end. Screenshots include the whole display. Never use a personal device. A run succeeds only when the trace ends with `PASS`. Keep the fingerprint, hashes and PNGs together. The [automated test](https://github.com/forma-works/aosp-based-os/actions/workflows/reading.yml) uses an Android 15 emulator and retains its evidence for seven days.

### Check rotation and capture a demo

On a clean, unlocked phone emulator with rotation initially free, add `--rotate` to check landscape and portrait. Add `--record` to save a silent `reading.mp4` of the first session sequence. The recorder needs Android screen recording support at 720 × 1600. It records the whole screen. Use an isolated guest with synthetic data. Both options are independent.

~~~sh
python3 -B "$lab/check.py" --serial "$ANDROID_SERIAL" --rotate --record --evidence "$out/demo"
~~~

The checker reads the foreground window and rotation before comparing the screen and state. If the requested orientation never appears, inspect `waiting` entries and the screenshot for a lock screen, overlay or unsupported rotation. A wrong value on the visible screen fails immediately. Taps use the current button bounds.

## Follow an edit

1. **Compute the proposal.** The existing standalone runner executes `twenty.luau` on Android. The script returns a decimal string. The Python harness checks it and passes the value to the test activity through an intent. Only the two reviewed scripts run under ADB shell.
2. **Validate and save.** `Reading.edit` accepts whole minutes from 1 to 120 in canonical decimal form. The activity saves the current and previous defaults locally. The intent carries data only. It cannot evaluate a script.
3. **Request a session.** A tap on Start snapshots the default and assigns a request number. Repeated starts while pending or active do nothing. Allow returns a deadline on Android's elapsed clock. Deny returns zero.
4. **Edit while active.** `thirty.luau` changes the default. The APK stays installed. Compare `active.png` and `edited.png` with the trace. Each tuple contains the latest request number, pending minutes, deadline in elapsed milliseconds and saved minutes. Only the fourth field should change.
5. **Try to break recovery.** An invalid 121-minute edit must leave both values intact. Cancel request 2, start request 3 and deliver the late reply for 2. Request 3 must stay pending until denied. After a force-stop, the default should still be 30. Undo restores 20.
6. **Exercise the limits.** After undo, test ten durations from 1 to 120 and reject `0`, `001`, `1200` and `ten`. These inputs go directly to the activity. Only the two reviewed scripts run as Luau. Request 120 minutes, change the next default to 20, and approve the pending request. It should still start for 120 minutes. Kill the process and reopen. Expect idle with a 20-minute default.

## Extend the test

Change `thirty.luau` to return `tostring(45)`. Update the independent expectations in `check.py` for the new default, pending minutes and restored state. Keep the 20-minute active value, deadline comparison and undo expectation. Run with a fresh evidence directory.

If a check fails, compare the state trace with the view hierarchy and screenshot. A wrong fourth field points to proposal validation or storage. A changed third field after an edit points to session ownership. A correct trace with an incorrect label points to rendering. Reload times cover script execution and intent delivery. They exclude UI verification and phone startup.

## What remains open

This experiment tests a native screen and local revision handling. The script runs when the harness loads a revision. The Android button runs native code. There is no model request, Settings integration, clock gesture or real notification service. Android retains a small session object across configuration changes. It contains the timer state and the last cancelled request number and holds no reference to the old activity. After process death, only the saved default and its undo value survive. A production host must reconcile with the actual service after restart and preserve manual overrides. See [Port Reading](../port-a-demo/) for the full acceptance test.
