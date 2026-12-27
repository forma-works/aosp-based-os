---
layout: guide
title: Research and evidence
nav_title: Research
nav_order: 70
nav_id: research
permalink: /research/
---

# Research and evidence

Use these experiments to check a design assumption. Each result applies to its fixture and revision. Start with the [reader regression guide](../testing/) to add a test.

| Design decision | Relevant evidence |
| --- | --- |
| Can a layout change without losing taps? | [Home lab](../home-lab/) and [device evidence](#home-screen-checks) |
| Can a saved edit move an active deadline? | [Reading lab](../reading-lab/) and [device evidence](#reading-session-checks) |
| Bind a value or transform existing text? | [Compare three Luau APIs](../choosing-an-api/) |
| Ask for clarification or use a default? | [Replay spoken requests](../spoken-requests/) |
| Identify a panel across app updates | [Independent apps](../independent-apps/) and [duplicate group names](../two-spaces/) |
| Change the script or expand host authority? | [Capability boundaries](../capability-boundary/) |
| Trust a label or wait for fresh data? | [Reader invariants](../discovering-invariants/) and [chat readiness](../chat-readiness/) |

## Home screen checks

See [how to run the Home lab](../home-lab/#run-the-android-checks). Compare the layout and the progress separately. The goal belongs to the layout. Taps belong to the person using it.

Run the [same Home revision](https://github.com/forma-works/aosp-based-os/tree/847aa7e2da351cbbbdd983a62add21d05bdef7ee/experiments/luau-device/home) on a fresh x86_64 emulator. The December 27, 2026 checks covered the app drawer, a return from Settings using the system Home button, discard, preview, recovery and a second study dashboard. Each job also ran eight host bridge tests and the Java storage and progress checks.

| Android emulator | Captured states passed | Card orders passed | Invalid edit sets rejected | Original Home restored |
| --- | ---: | ---: | ---: | --- |
| [15, build 12960925](https://github.com/forma-works/aosp-based-os/actions/runs/52153675266/job/161270247830) | 18 | 24 | 9 | Yes |
| [17, build 16571990](https://github.com/forma-works/aosp-based-os/actions/runs/52153675266/job/161270247510) | 18 | 24 | 9 | Yes |

Both jobs produced the following sequence. The screenshots in the guide come from an [earlier Android 15 job](https://github.com/forma-works/aosp-based-os/actions/runs/52152037472/job/161264977871) with the same native launcher.

| Action | Water | Passport | Clocks |
| --- | --- | --- | --- |
| Save travel layout, pack passport, count twice | 2 / 6 | Checked | Buenos Aires |
| Preview higher goal and night theme | 2 / 8 | Checked | Buenos Aires and Rome |
| Save, count once, stop the app and reopen it | 3 / 8 | Checked | Buenos Aires and Rome |
| Undo the layout | 3 / 6 | Checked | Buenos Aires |

**Failure cases.** A cancelled reply arrived while the next request was pending. The launcher ignored it. Unsupported and declined changes left the saved bytes unchanged. Replacing the record with invalid data opened the recovery screen. Cancel preserved the damaged record and an explicit reset restored the default layout. After teardown, the original launcher held the Home role again.

**Reproduce the composition checks.** Run the same checker and look for `Recipe: 24 permutations` and `Rejected 9 invalid edit sets` in the trace. The [probes](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/home/probes.py) permute four card types, then reorder, edit and delete cards. For each permutation, the test compares the exact UTF-8 output with an independently assembled layout. Negative cases include a duplicate ID, a type change, a command to launch Settings and a ninth card.

The checker supplies the edit lists. These results cover native behavior and composition. They cannot establish how often a model correctly interprets a request, whether a physical device will keep the launcher responsive, or how the production sandbox should work.

## Reading session checks

One run per guest on December 27, 2026 exercised the same [Reading lab revision](https://github.com/forma-works/aosp-based-os/tree/364e85576a56b13b54000cf6d421b138859f72bc/experiments/luau-device/reading). Both runs passed 13 state and screen checks. The values below are deadlines in milliseconds since guest boot. Compare them only within one row.

| Android guest | Before edit | After edit to 30 | After rejected edit to 121 |
| --- | ---: | ---: | ---: |
| [Android 15 emulator](https://github.com/forma-works/aosp-based-os/actions/runs/52111683575) | 1285614 | 1285614 | 1285614 |
| Android 17 Cuttlefish | 1280166 | 1280166 | 1280166 |

The active session kept its original deadline. A subsequent start requested 30 minutes. After cancellation the old response left request 3 pending. Denial returned the screen to idle. The saved 30-minute default survived process restart. Undo restored 20.

**Negative control.** In a disposable copy on Android 17, the Late reply button sent the current request number instead of the cancelled one. The unchanged test failed at `late`. It expected request 3 to be pending for 30 minutes with no deadline. The faulty activity had already started a timer. This is why the callback must carry the identifier captured when the request was made. Looking up the current identifier on arrival defeats the check.

Both guests ran the same standalone Luau runner. The lab passes a validated duration from the runner to a native test activity. A simulated response supplies the deadline. The result establishes how the lab handles edits. It leaves notification policy, caller exceptions and service reconciliation after restart untested.

Reproduce with the [guest instructions](../reading-lab/#run-on-a-disposable-phone). The following fingerprints identify the tested Android images.

~~~text
google/sdk_gphone64_x86_64/emu64xa:15/AE3A.240806.043/12960925:userdebug/dev-keys
generic/aosp_cf_x86_64_only_phone/vsoc_x86_64_only:17/CP4A.261205.010/17174557:userdebug/test-keys
~~~

### Editing and rotating the screen

The [expanded Android 15 run](https://github.com/forma-works/aosp-based-os/actions/runs/52117375363) exercised the [retained session implementation](https://github.com/forma-works/aosp-based-os/tree/2568a8e0a1ec533e0b25c7f01d54370cbe3f3039/experiments/luau-device/reading). All 33 screen and state comparisons passed. The deadline was 1,313,235 ms at approval, after changing the default, in landscape, back in portrait and after rejecting 121 minutes. A separate 120-minute request kept its full duration while the next default changed to 20. A cold launch returned to idle with 20 saved.

Run the [state tests](../reading-lab/#run-without-android) to cover the 14,400 ordered pairs of allowed durations. The emulator exercises selected inputs through Android and the full range runs in the Java state model. The earlier Android 17 result covers the original 13 checks only. The Android lab uses simulated approvals throughout.

## Device binding measurements

On December 26, 2026 we ran ten warm trials on Android 17 Cuttlefish, build 17174557, with the x86_64 userdebug image and an N2 host with 16 vCPUs. The test used the Android NDK r27d compiler. Removing unused symbol information at link time reduced the median native cycle from 418 ms to 323 ms in two consecutive batches.

| Timed work in the second batch | Median | Slowest |
| --- | ---: | ---: |
| Compile the operation and link the runner | 44 ms | 48 ms |
| Push, set executable permissions and verify the digest | 232 ms | 235 ms |
| Run the script and check the returned value | 46 ms | 47 ms |
| **Native edit to verdict** | **323 ms** | **328 ms** |
| **Script change alone** | **47 ms** | **48 ms** |

The native clock starts after writing the corrected source and ends after the assertion. Each total is timed per trial. The script-only row uses the installed executable and skips the build and push. Neither path rebuilds Android.

The measurements exclude initial setup, the deliberate fault run, model inference, browser interaction and boot. They tell us how fast we can test a small operation inside Android.

## UI fixture measurements

We used Android 17 Cuttlefish build 17174557 on an x86_64 guest, a 16-vCPU N2 host and a warm Luau build on 26 December 2026.

| From edit to verdict | Trials | Median | Slowest |
| --- | ---: | ---: | ---: |
| Luau only, pixel match | 10 | 222 ms | 269 ms |
| Native binding, pixel match | 10 | 543 ms | 582 ms |
| Native binding, Codex review | 4 | 4.59 s | 5.28 s |

The native clock starts just after writing the source. We alternated the text limit between 79 and 80 bytes in a temporary copy. The median build took 55 ms, deployment and digest verification 232 ms, dispatch 46 ms and screenshot comparison 211 ms. Each total was timed directly. The script-only trial sends the reverse edit to the installed runner. Neither path rebuilds Android.

The Codex path includes the fixed settling delay, image assembly, CLI startup, inference and answer validation. Its four totals were 5.278, 4.690, 4.382 and 4.497 seconds. All paths exclude boot, fixture installation, preparing references, the deliberate failure and time spent deciding or writing the edit.

[Open the independent screen comparison](../assets/inbox-comparison.png). The middle panel is the unchanged attempt. A comparison against the same renderer can miss bugs in that renderer.
