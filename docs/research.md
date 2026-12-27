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
| Bind a value or transform existing text? | [Compare three Luau APIs](../choosing-an-api/) |
| Ask for clarification or use a default? | [Replay spoken requests](../spoken-requests/) |
| Identify a panel across app updates | [Independent apps](../independent-apps/) and [duplicate group names](../two-spaces/) |
| Change the script or expand host authority? | [Capability boundaries](../capability-boundary/) |
| Trust a label or wait for fresh data? | [Reader invariants](../discovering-invariants/) and [chat readiness](../chat-readiness/) |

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
