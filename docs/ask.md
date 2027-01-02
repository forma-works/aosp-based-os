---
layout: guide
title: Ask Forma from any app
permalink: /ask/
nav_order: 11.25
nav_title: Ask Forma
---

# Ask Forma from any app

Open Clock and bring up **Ask Forma**. Try “What app am I in?” followed by “Show notification settings for this app”. Check that the button names Clock. Close the sheet with **×** and try the same words in Settings. The destination should change with the app.

<div class="fixture-pair">
  <figure>
    <img width="1080" height="2400" src="../assets/ask-over-settings.png" alt="The Ask Forma sheet over the Settings app with the current app label and two suggestions">
    <figcaption>Ask over Settings on Android 17</figcaption>
  </figure>
  <figure>
    <img width="1080" height="2400" src="../assets/ask-corrected.png" alt="A conversation that changes Wi-Fi to Bluetooth. Only Open Bluetooth settings remains available.">
    <figcaption>Only the latest suggestion can be opened</figcaption>
  </figure>
</div>

## Open the sheet

- **Quick Settings.** Edit the tiles and add **Ask Forma**. Pull down the shade over an app and tap the tile.
- **[Browser viewer](../home-lab/#control-a-remote-phone).** Press **Ask Forma** below the phone. Type a question in the viewer, press **Type on phone**, then tap **Ask** on Android.
- **Selected text.** Select text and choose **Ask Forma** in the selection menu, or share plain text with Ask Forma. Tap the excerpt to expand it, then try “Summarize this text”.
- **General questions.** Launch **Ask Forma** from the app drawer. The APK also declares an Android Assist entry point. Installing it leaves the default assistant unchanged.

Check the label below the title. An app name means Forma has a hint about where you started. **General** means there is no app context. This can happen when the tile cannot identify a single visible app. **Shared text** means you supplied an excerpt of up to 2,000 characters. This conversation only returns text. Close the sheet and open a fresh one to request an action. Ask cannot read the rest of the screen. Each question accepts up to 500 characters. Follow-ups can use the last three exchanges in the open sheet.

## Review a suggestion

Ask can answer questions, suggest opening an installed app, or point to a specific Settings page. Check the destination before tapping the button. Opening a page leaves you in control of changing the setting. Ask cannot operate arbitrary app controls, schedule tasks or take voice input. See the [agent plan](../agent-plan/) for proposed capabilities.

Try “Open Clock”. Before tapping the proposed button, type “Actually, Files”. The new button should offer Files. For “Open notifications”, try “Only this app” to narrow the destination. A correction changes a pending suggestion. It cannot undo something you already opened.

## Hand off a Home request

For “Add a Tokyo clock to my Home screen”, tap **Review in Forma Home**. You can edit or cancel the draft before sending it to the Home author. Use **Request preview** and review the clock before saving. This handoff needs the separate [Home APK and listener](../home-lab/). Home requests have a 240-character limit.

<div class="fixture-pair">
  <figure>
    <img width="1080" height="2400" src="../assets/ask-home-controls.png" alt="General Ask Forma at the top of the launcher. Edit Home is a separate button at the bottom.">
    <figcaption>Ask a question or edit the layout</figcaption>
  </figure>
  <figure>
    <img width="1080" height="2400" src="../assets/ask-home-draft.png" alt="The clock request in an editable Home draft, with Cancel and Request preview buttons">
    <figcaption>The request is still editable</figcaption>
  </figure>
</div>

Older Home builds show **Copy request and open Home** instead. This replaces the Android clipboard. Tap **Ask Forma** inside the older launcher, paste the request, then tap **Request preview**.

Use synthetic data. A development host receives the question, context, recent turns and available app labels over ADB. It handles shortcuts and runs the language model locally. A model reply cannot launch an app by itself.

## Develop on a Mac without a phone

Use Python 3.9+ on Apple silicon. In Finder, open **scripts → Ask-Forma.command** to chat with the local model in Terminal. Alternatively, run the commands below from the repository root. The build check is optional. Pass `--all` to include Home and Reading and run their Java tests.

~~~sh
ask=experiments/luau-device/ask
bash "$ask/mac-check.sh" --all
./scripts/Ask-Forma.command --app Clock
~~~

Type `/app Files` to change apps or `/share Boarding moved to gate C3` to attach text. Ask “Which gate?” Use `/quit` to stop the session. The terminal prints proposals only. The first run caches the [build tools](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/ask/MAC-NATIVE.md) and [Qwen model](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/ask/MAC.md) under `.forma-cache`. Run one model client at a time.

To test Home layouts, run `bash "$ask/mac-check.sh" --replay` with Git, CMake and a C++17 compiler. The Mac builds the same Luau revision used on Android and runs [recorded Home edits](../home-lab/#measure-one-correction) through the Java layout and journal. This checks how a proposed layout behaves after save, reopen and undo.

Record both turns of the synthetic scenarios, then replay them offline.

~~~sh
run=$(mktemp -d)
bash "$ask/mac-model.sh" python3 -B "$ask/trials.py" --out "$run/turns.jsonl"
python3 -B "$ask/trials.py" --replay "$run/turns.jsonl" --review
~~~

The scores measure the proposed action and destination on the first attempt and within one correction. Read both replies against each case’s rubric to judge answer quality. See [the recorded comparison](../research/#what-can-ask-forma-do-with-one-correction) for the fresh set and its remaining failures.

## Test Android independently

The [Android 17 workflow](https://github.com/forma-works/aosp-based-os/actions/workflows/ask.yml) builds both APKs and boots a fresh GitHub-hosted emulator. It checks app identification, returning to two apps, replacing a pending shortcut, text sharing and cancelling an editable Home draft. For a real model answer, select **Run workflow** and enable **live**. Open the completed run and download **ask-android-17** to inspect the screens for seven days. [This run](https://github.com/forma-works/aosp-based-os/actions/runs/53324846171) passed with the local model.

To try the sheet yourself, use an unlocked, disposable Android 17 emulator or Cuttlefish guest with ADB available. The listener accepts arm64 and x86_64 virtual guests and rejects physical phones. After the Mac build, choose the serial from `adb devices` and run the listener while interacting with Android.

~~~sh
ask=experiments/luau-device/ask
adb devices
export ANDROID_SERIAL=emulator-5554  # Replace with your guest serial
apk="${FORMA_CACHE:-$PWD/.forma-cache}/native/lab/ask.apk"
adb -s "$ANDROID_SERIAL" install --no-incremental --user 0 "$apk"
bash "$ask/mac-model.sh" python3 -B "$ask/listen.py" --serial "$ANDROID_SERIAL"
~~~

Press Ctrl+C to stop the local listener and model.
