---
layout: guide
title: Verifying a visible change
permalink: /visible-change/
nav_order: 39
nav_title: Visible changes
---

# Verifying a visible change

Imagine a small inbox card. You ask it to show how many messages arrived. You still need to know which conversation they belong to. That gives us two things to check **on the screen**. The title must change from “Inbox” to “3 new messages” and the lower label must still say “Team chat”.

~~~lua
ui.setText("title", "3 new messages")
return "sent"
~~~

<div class="fixture-pair">
  <figure><img alt="Inbox above Team chat" src="../assets/inbox-before.png"><figcaption>Before the script</figcaption></figure>
  <figure><img alt="3 new messages above the unchanged Team chat label" src="../assets/inbox-after.png"><figcaption>After the script</figcaption></figure>
</div>

These are crops from Android screenshots. The message count is synthetic. The test app owns both regions and has no access to a messaging app.

## What the script controls

[Board.java](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/ui/Board.java) creates two Android text views. It owns their position, colors and lifetime. The script chooses a region and supplies the words. A later request such as “Show the project name underneath” can use the same operation.

~~~lua
ui.setText("detail", "Project Atlas")
return "sent"
~~~

The test binding accepts exactly two strings. The first is `title` or `detail`. The second is 1–80 printable ASCII bytes. Unknown regions, other types and invalid lengths raise a Luau error. The text limit and the two names belong to this experiment. A real host would need to define its own available regions, text handling and permissions.

[ui.cpp](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/ui/ui.cpp) passes the values as separate arguments to Android’s activity manager. The component is fixed. When the board is already on top, Android delivers the request to its existing activity. The activity replaces one label and leaves the other alone. The operation returns no value. The script returns `"sent"` for the test runner.

## How a successful command can fail

We changed one key in a temporary copy of the C++ binding. Android accepted the command and Luau returned `"sent"`. The app ignored the unknown key. The screenshot was byte-for-byte identical to the original.

[The verifier](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/ui/check.py) catches that failure in two ways.

**A repeatable pixel check.** First it drives the fixture directly, bypassing Luau, to capture the original and expected screens. It checks that their difference is confined to the upper half, then restores the original. After each script it captures Android frames until both regions match the expected pixels or the three-second deadline expires. It excludes the top and bottom eighths of the display to avoid system bars. It also checks the reverse change back to “Inbox”.

**A separate Codex review.** Each review starts with a fresh build and dispatch. After 250 ms the harness takes one screenshot without preselecting a matching frame. Codex sees the original on the left and two candidates in shuffled order. One comes from the broken binding. The prompt asks for both labels in all three panels and the winning position. The harness checks the entire answer. Codex got all four trials right, with the correct screen twice in each position.

[Open the first three-panel comparison](../assets/inbox-comparison.png). The unchanged attempt is in the middle.

The pixel check is useful for fast regression tests. It shares the app’s renderer with its reference, so a bug in that renderer can affect both images. Reading the labels independently helps catch that blind spot. Four trials on one simple layout tell us little about complex screens.

## How long does a change take?

We used Android 17 Cuttlefish build 17174557 on an x86_64 guest, a 16-vCPU N2 host and a warm Luau build on 26 December 2026.

| From edit to verdict | Trials | Median | Slowest |
| --- | ---: | ---: | ---: |
| Luau only, pixel match | 10 | 222 ms | 269 ms |
| Native binding, pixel match | 10 | 543 ms | 582 ms |
| Native binding, Codex review | 4 | 4.59 s | 5.28 s |

The native clock starts just after writing the source. We alternated the text limit between 79 and 80 bytes in a temporary copy. The median build took 55 ms, deployment and digest verification 232 ms, dispatch 46 ms and screenshot comparison 211 ms. Each total was timed directly. The script-only trial sends the reverse edit to the installed runner. Neither path rebuilds Android.

The Codex path includes the fixed settling delay, image assembly, CLI startup, inference and answer validation. Its four totals were 5.278, 4.690, 4.382 and 4.497 seconds. All paths exclude boot, fixture installation, preparing references, the deliberate failure and time spent deciding or writing the edit.

## Run the experiment

Start with the [device model prerequisites](../device-model/#try-it-on-cuttlefish). Use a disposable Cuttlefish guest with a clean screen. Add JDK 21, zip, Python with Pillow and the AOSP SDK prebuilts. Run from the repository root with your guest serial and SDK path.

~~~sh
export ANDROID_SERIAL=127.0.0.1:6520
export SDK="$HOME/aosp/prebuilts/sdk"
ui=experiments/luau-device/ui
bash "$ui/install.sh"
python3 -B "$ui/check.py" --serial "$ANDROID_SERIAL" --evidence /tmp/forma-frames
~~~

Install once per guest. The installer generates a temporary signing key. To reinstall, remove the disposable app first with `adb uninstall works.forma.fixture`. To repeat the visual review, sign in to Codex CLI and append `--reviews 4` to the Python command. This sends the cropped screenshots to Codex. The default runs local pixel checks only.

Use trusted scripts and synthetic screens only. The runner has ADB shell privileges and the test activity is exported. Only the fixture build enables `FORMA_UI_FIXTURE`. Updating Settings, drawing over another app and handling real conversations are still open questions.

[Previous · Reading the device model](../device-model/) · [Next · Choosing an abstraction](../choosing-an-api/)
