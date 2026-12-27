---
layout: guide
title: Change an Android label
permalink: /visible-change/
nav_order: 14
nav_title: Edit a label
---

# Change an Android label

Change the title of the synthetic inbox while preserving its detail. The UI fixture adds a binding to the [standalone host](../device-model/). It controls only the exported test activity.

<div class="fixture-pair">
  <figure><img alt="Inbox above Team chat" src="../assets/inbox-before.png"><figcaption>Before</figcaption></figure>
  <figure><img alt="3 new messages above Team chat" src="../assets/inbox-after.png"><figcaption>Expected</figcaption></figure>
</div>

## Run the experiment

Complete the [guest checks](../device-model/#try-it-on-cuttlefish) first. Add JDK 21, zip, Python with Pillow and the AOSP SDK prebuilts. Use a disposable guest with a clean screen. From the repository root, set the path to your SDK prebuilts and install once.

~~~sh
export SDK="$HOME/aosp/prebuilts/sdk"
ui=experiments/luau-device/ui
bash "$ui/install.sh"
~~~

The installer creates a temporary signing key each time. If a previous test installation blocks replacement, remove only that disposable package with `adb -s "$ANDROID_SERIAL" uninstall works.forma.fixture` before reinstalling.

## Check the baseline

~~~sh
frames=$(mktemp -d)
python3 -B "$ui/check.py" --serial "$ANDROID_SERIAL" --runs 1 --evidence "$frames"
ls "$frames"
~~~

Expect `before.png`, `broken.png` and `after.png`. Compare both labels. The verifier intentionally sends a misspelled key first. That dispatch succeeds but leaves the original pixels intact. The corrected build must display the new title within three seconds and restore the original after reset.

## Make your own change

In `ui/update.luau`, change the title and keep the result string.

~~~lua
ui.setText("title", "4 new messages")
return "sent"
~~~

In `ui/check.py` change the independent reference to `after = reference('title', '4 new messages')`. Leave `before`, `reset` and the lower label unchanged. Repeat the baseline commands with a fresh evidence directory. Confirm the detail still says “Team chat”.

## Binding contract

`ui/ui.cpp` accepts exactly two strings. The first is `title` or `detail`. The second contains 1–80 printable ASCII bytes. The function returns no values. `"sent"` comes from the script. `ui/Board.java` owns the views and their lifetime. Only the build with `FORMA_UI_FIXTURE` registers the UI table.

If `mismatch.png` appears, first check for overlays or a locked guest. Then compare the region name and activity extras with `Board.java`. If the reference itself fails, inspect the direct activity launch before changing Luau. Never generate the expected frame through the binding under test.

Use the default local pixel comparison for iteration. Optional `--reviews` runs send screenshot crops to Codex CLI. Keep personal screens out of this guest. See [test design](../testing/) for independent checks.
