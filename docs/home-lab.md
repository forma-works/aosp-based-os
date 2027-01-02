---
layout: guide
title: Build a home screen from a request
nav_title: Home lab
nav_order: 24
permalink: /home-lab/
---

# Build a home screen from a request

> “Give me a mint travel dashboard with Buenos Aires time, a counter for six glasses of water and a checkbox for my passport.”

Check the passport and add two glasses. Then ask for a new goal of eight, a Rome clock and a dark theme. The preview should show **2 / 8** and a checked passport. Save, add one more glass and undo the layout. Expect **3 / 6**. The layout changed twice. All three glasses still count.

<div class="fixture-pair">
  <figure>
    <img width="468" height="1040" src="../assets/home-packed.png" alt="Android launcher with the Buenos Aires clock, two of six glasses and Passport checked">
    <figcaption>Saved dashboard on Android 15</figcaption>
  </figure>
  <figure>
    <img width="468" height="1040" src="../assets/home-refined.png" alt="Night preview keeps the tick and two glasses, raises the goal to eight and adds Rome time">
    <figcaption>Preview before the next save</figcaption>
  </figure>
</div>

[Forma Home](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/home) is a debuggable launcher for disposable Android guests. A connected development machine handles requests. Android runs the saved layout by itself. The launcher can occupy the Home role during a test. It runs as an app alongside the stock launcher. It does not modify the AOSP image or Launcher3.

**What this tests.** A request can change a layout while the person keeps using the same data. The [device checks](../research/#home-screen-checks) exercise Android with known replies. For language understanding, use the [bilingual benchmark](../spending/#evaluate-a-change-to-the-author) or [manual trials](#check-language-understanding).

To work with a real category chart and private entries, follow the [expense tracker](../spending/). It covers local model generation, a second request that changes the report and two kinds of undo.

**Apps** opens the native drawer. The APK declares a [package visibility query](https://developer.android.com/training/package-visibility/declaring#intent) for launcher entries, including when Forma is installed alongside another launcher. The drawer looks up activities for the current profile when opened and launches the entry you tap. The app list stays out of the layout, saved history and author request. The model cannot launch apps. No permission to query all installed packages is requested.

## Control a remote phone

The [browser viewer](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/viewer) shows the Android display and relays your taps, drags and typing. It refreshes a few times a second at most. Wait for the next frame before repeating a tap. The viewer can control any app visible on the guest. Use a disposable guest and synthetic data only. Keep the viewer, ADB and model ports private.

Start the [Home app and local listener](../spending/#run-the-conversation) on a Linux host with one unlocked guest. In another terminal on the same host, select the same serial from `adb devices`. Use Python 3.10+ and put `adb` on your path. Pillow is optional for smaller frames.

~~~sh
viewer=experiments/luau-device/viewer
python3 -B -m unittest discover -s "$viewer"
python3 -B "$viewer/viewer.py" --serial "${ANDROID_SERIAL:?Choose a disposable guest}"
~~~

From your computer, forward the loopback port with `ssh -N -L 127.0.0.1:8080:127.0.0.1:8080 YOUR_VM` and open `http://127.0.0.1:8080/`. On Google Cloud you can instead run the following in [Cloud Shell](https://cloud.google.com/shell/docs/using-web-preview) with the right project selected. Substitute the instance name and zone.

~~~sh
gcloud compute ssh YOUR_VM --zone YOUR_ZONE --ssh-key-expire-after=15m -- \
  -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=20 \
  -L 127.0.0.1:8080:127.0.0.1:8080
~~~

Choose **Web Preview** on port **8080**. Keep the tunnel open. **Ask Forma** below the phone brings up the [system-wide assistant](../ask/) over the current app when the Ask APK and listener are installed. **Forma Home** opens the layout lab. **Home** opens the guest’s default launcher. Use **Wake** and swipe up if the phone sleeps.

1. Press **Forma Home** in the viewer. In the launcher, tap **Edit Home** at the bottom, then tap the text field. Older builds and the standalone Home lab label the editor **Ask Forma**. Type “Give me a counter for six glasses of water” in the viewer. Click **Type on phone**. This types into the focused field. The shortcut accepts up to 240 printable ASCII characters.
2. Verify the text on Android, tap **Request preview**, then **Save layout** if the goal is six. Tap **+** twice.
3. Repeat with “Add a clock for Tokyo”. Check the clock and **2 / 6** together. Save. **Undo layout** should remove the clock and keep both glasses.

We tested these two requests on Android 17 with the local Qwen author. The browser receives screen images. Only the request and public layout go to the author. A remote viewer gives a human control of Android. The model has no access to its controls.

When finished, interrupt the tunnel, viewer and listener with Ctrl+C, stop the model and shut down the test VM. Closing the preview alone leaves compute running. See the [agent plan](../agent-plan/) for proposed voice, scheduling and recovery behavior.

## Correct a request

If a preview only does part of what you asked, tap **Discard**, then **Edit request**. Your saved screen stays in place. The editor reopens your words, including the part the preview missed. You can also edit after a question, a refusal or a reply that repeats the current layout.

Saving changes the Home layout only. A checkbox named “Wi-Fi” still needs a manual tap and cannot change the radio. A note saying “Call Alex at noon” cannot set an alarm. The reminder at the top of the preview comes from the launcher. Always check that the proposed controls actually do what you wanted.

For example, suppose you ask for night mode, Rome time and a water goal of eight. If the preview shows Rome but still says 2 / 6, discard it. Edit the request to name the Water counter. Check for 2 / 8, Rome and the night background together before saving.

**Request preview** sends the entire edited request and the current public layout under a fresh ID. Include everything you still want. The author sees no conversation history or discarded preview. **Cancel** closes the editor without sending. With both apps installed, **Edit Home** opens a blank field and **Ask Forma** opens the general assistant.

Home keeps one submitted draft in memory during review and correction. Saving, changing progress, cancelling a pending request or restarting the process clears it. The draft stays out of the saved layout and undo history.

Here is the [Android 15 check](https://github.com/forma-works/aosp-based-os/actions/runs/53299247080) with fixed replies. The first request leaves the card unspecified. After the user adds “namely Passport”, the preview moves the checked card to the top. Water stays at two of six.

<div class="fixture-pair">
  <figure>
    <img width="1080" height="2400" src="../assets/home-revise.png" alt="The editor retains the request to move one of my cards to the top">
    <figcaption>Edit the original wording</figcaption>
  </figure>
  <figure>
    <img width="1080" height="2400" src="../assets/home-revised.png" alt="Passport is checked and first in the preview, with the Buenos Aires clock and Water at two of six below it">
    <figcaption>Review the new order before saving</figcaption>
  </figure>
</div>

### Measure one correction

The [132 scenarios](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/eval/home/SCENARIOS.md) include ordinary Home edits, ambiguous targets, app actions written as literal text, compound layouts and unsupported app or Android features. Each has two complete requests written in advance. The model sees only the current wording and the original public layout. Supply only synthetic data.

[See the results](../research/#how-often-does-one-correction-work) or replay the four recordings from the repository root with Python. The separate `surfaces` set gives the same name to a Home card and something in another app or Android. A pair passes if the author builds the right Home screen and explicitly declines both wordings targeting the other place.

On Apple silicon, `bash experiments/luau-device/ask/mac-check.sh --replay` builds the APKs and replays all four recordings through the compiled Luau and Java code. This uses Git, CMake and a C++17 compiler. The [Mac guide](../ask/#develop-on-a-mac-without-a-phone) also covers trying new questions locally.

~~~sh
bench=experiments/luau-device/eval/home
results=experiments/luau-device/eval/results/recovery-f8e7c5c
(cd "$results" && shasum -a 256 -c SHA256SUMS)
for author in local grounded; do
  python3 -B "$bench/one_correction.py" --author "$author" --replay "$results/$author.jsonl"
  python3 -B "$bench/one_correction.py" --author "$author" --suite surfaces --replay "$results/surfaces-$author.jsonl"
done
~~~

For a new run, start the [local model server](../spending/#run-the-conversation) on port 18085. Use a JDK with Java 11 support, Python 3.10+, Git, CMake and a C++17 compiler. From the repository root, build the trusted recipe runner and check the responses against the same code after each run. To repeat the app comparison, add `--suite surfaces` to both commands and use fresh output paths.

~~~sh
bench=experiments/luau-device/eval/home
work=$(mktemp -d)
bash "$bench/build-probe.sh" "$work/probe"
for author in local grounded; do
  python3 -B "$bench/one_correction.py" --author "$author" --probe "$work/probe" --out "$work/$author.jsonl"
  python3 -B "$bench/one_correction.py" --author "$author" --probe "$work/probe" --replay "$work/$author.jsonl"
done
~~~

The probe uses the pinned Luau revision without device bindings, the Home recipe and the app’s Java layout and journal code. Before inference, every target must survive a save, reopen and undo. Candidate previews undergo the same checks in memory, including discard and preservation of seeded ticks and counts. Run the Android checks below for the actual controls and app lifecycle. Replay without a probe checks the recorded model outputs and applies accepted edits in Python, trusting the recorded decision about which proposals reached preview.

## Run without a phone

Use Python 3.10+ and a JDK with Java 11 support from the repository root.

~~~sh
home=experiments/luau-device/home
python3 -B "$home/test_bridge.py"
out=$(mktemp -d)
javac --release 11 -d "$out" "$home"/{Layout,Journal,Ledger,JournalTest,LedgerTest}.java
java -ea -cp "$out" works.forma.home.JournalTest
java -ea -cp "$out" works.forma.home.LedgerTest
~~~

Change a checkbox label or a goal in `JournalTest.java`. Keep the same ID. Run again and check that taps survive. Then substitute a note for the counter under its original ID. The journal must reject the change.

## Try a packing list or a time-zone change

Ask the [local author](../spending/#run-the-conversation) for “Add checkboxes for Passport and Charger”. The preview should show two unchecked boxes. Save once and tick Charger. Ask “Rename Charger to Adapter”. The tick belongs to the original card ID. Saving the rename, reopening Home and undoing the layout should bring back a checked Charger and an unchecked Passport.

Try “Lista de compras: Pan, Leche y Café” or “Shopping list: Milk, Bread, Coffee”. For an explicit list the host splits the items on commas, semicolons and the words *and* or *y*. The model sees only the request and must return the same labels in order. The bridge checks every label, generates distinct IDs and submits the complete edit list to the existing Luau recipe. If a box repeats an existing label or the result would exceed eight cards, the bridge declines the whole list. Rephrase item names that contain a separator. A request outside the recognized list forms can still produce an incomplete proposal. Review every item before saving.

You can also put the items first. Try “I need Tea, Coffee and Cake as three items I can tick off” or “Dejame Té y Café para ir tildando”. Check that the preview has one box per item. The bridge recognizes a limited set of endings and checks an explicit count in the English form. A mismatch in a recognized list cancels the proposal.

When two counters are visible, you can name the one to leave unchanged. Try “Raise Walks to nine. Leave Reading alone.” The review checks that just one proposed goal changes and that the other clause names a different counter. It rejects a rename, a change to the protected counter or an unclear target. Check the proposed number before saving.

For a clock labeled Shift, try “Set the Shift clock to Seoul time”. For a clock labeled Turno try “Cambiá Turno a la hora de Nueva York”. When one existing clock is named explicitly in a time change, the model gets the request and clock label and proposes a time zone. The bridge checks the zone against the host time-zone database and preserves the card ID and label. Android checks its own list of available zones before rendering. The system time zone stays unchanged.

Now ask “Cambiá Turno a la hora de Madrid y despertame a las ocho”. Home cannot set an alarm. The local bridge checks common alarm and wake-up instructions in English and Spanish, even if the model returns a valid zone. Expect **No supported change** and the previous clocks. These language checks cannot catch every phrasing. Discard any preview that only covers part of a request.

### Run the everyday checks

Use the same clean guest and APK as in the Android checks below. Each command needs an empty install slot and a new evidence directory. The first uses fixed replies. The second requires the local llama.cpp server. It sends seven live requests. First it previews a change to Walks while keeping Reading at one of five, then previews Tent and Compass as separate checkboxes. Both previews are discarded. The next five requests cover packing, private state, renaming, Seoul time and a Spanish request for Madrid time and an alarm. The starting counters and clocks are fixtures.

~~~sh
python3 -B "$home/check.py" --serial "$ANDROID_SERIAL" --apk "$out/home.apk" \
    --everyday --evidence "$out/counters"
python3 -B "$home/check.py" --serial "$ANDROID_SERIAL" --apk "$out/home.apk" \
    --everyday --live --evidence "$out/packing"
~~~

Look for the Reading goal to change from five to two with three sessions already complete. Add one session, discard a theme change, restart and undo. Reading should show four of five, Walks one of seven, and Library card should still be checked. In the live journey, verify that renaming a packed item preserves its tick. After the mixed request, check that Seoul and Tokyo survive a restart and that undo restores London. The checker compares the saved journal before and after the declined request, including the undo snapshot.

### Replay the everyday requests

The [recorded results](../research/#everyday-home-requests) include a baseline, two rounds of checklist phrasings and a separate set of follow-ups. From the repository root, replay the three December 31 captures without a model.

~~~sh
bench=experiments/luau-device/eval/home
results=experiments/luau-device/eval/results
for suite in everyday paraphrases transfer; do
    python3 -B "$bench/everyday.py" --suite "$suite" --replay "$results/$suite-b13560f.jsonl"
done
~~~

To compare the next revision on the same requests, replay the January 1 captures. The new `followup` set pairs a supported request with a similar request that adds another task or leaves the target unclear.

~~~sh
for suite in everyday paraphrases transfer followup; do
    python3 -B "$bench/everyday.py" --suite "$suite" --replay "$results/$suite-58839c6.jsonl"
done
python3 -B "$bench/everyday.py" --suite followup --replay "$results/followup-67fb90f.jsonl"
~~~

Use `--suite everyday --replay "$results/everyday-09aa7cb.jsonl"` to see the original 36 replies. The first list implementation is recorded in `paraphrases-first.jsonl`. For a live run with the local server, replace `--replay` and its file with `--out` and a new path. These tests give the model a public layout per request. Use the Android checks above for continuity across turns, restarts and undo.

## Try whole-request planning

Use this opt-in experiment with the [local model](../spending/#run-the-conversation) on a development host. Use a disposable guest with synthetic data. Start the server on loopback port 18085 and install the new APK before connecting the bridge. Run one listener at a time.

~~~sh
home=experiments/luau-device/home
python3 -B "$home/bridge.py" --serial "$ANDROID_SERIAL" --planned --listen
~~~

With Reading and Walks visible as counters, ask “Set one of the counters to a goal of nine”. If the target is unclear, Home can ask **Which card do you mean? Include its name.** Tap **Edit request** to correct your previous wording. Try “Set Walks to nine and leave Reading alone”. Tap **Request preview** to submit the revised request. Check both goals and tap **Discard**.

The planner lists the requested effects, the target, any cards to preserve, the checklist labels and the proposed value. The host rejects a plan with multiple effects or an unsupported action. Adding several checkboxes together counts as one effect. The host resolves visible labels to card IDs and constructs the edits. For new clocks, new counters and expense charts it asks the existing author for the details and checks the operation type.

A separate call to the same model sees the original request, public layout and compiled edits. It can accept the proposal, reject it as incomplete, or flag an ambiguous target. It cannot replace the edits. Only accepted proposals can reach the existing Luau recipe and Android preview. The model can misunderstand the same instruction twice. Check for missing items at either end of a list and make sure a card you asked to preserve has not changed.

### Verify clarification on a guest

Run this check separately from the interactive session. Use the same model server with the listener stopped, an empty install slot, the [built APK](#run-the-android-checks) and a new evidence directory. The test starts with one Reading session. It checks clarification, a new request naming Walks, discard, rejection of a combined edit and email request, restart and undo.

~~~sh
python3 -B "$home/check.py" --serial "$ANDROID_SERIAL" --apk "$out/home.apk" \
    --planned --evidence "$out/planned"
~~~

### Compare the two authors offline

Replay the [recorded comparison](../research/#does-planning-improve-whole-request-edits) with Python. Each transcript records the public fixture, outcome and elapsed time. The planned arm also records the plan and the reviewer decision when reached. Replay compares stored replies with expected edits, then runs the host checks on the recorded plans and decisions. A rejected proposal from the secondary author retains only the decision and outcome. No model or Android device is required.

~~~sh
bench=experiments/luau-device/eval/home
python3 -B "$bench/plan_report.py" --changes
~~~

To capture a new comparison on the same fixtures, start the pinned server and use a new directory. Running this again measures regression coverage. Use different prompts to evaluate generalization. The [benchmark workflow](https://github.com/forma-works/aosp-based-os/actions/workflows/author-eval.yml) can also run all three authors on all six suites with the `compare_plans` option.

~~~sh
capture=$(mktemp -d)
for suite in everyday paraphrases transfer followup unseen; do
    for author in baseline planned; do
        python3 -B "$bench/plans.py" --suite "$suite" --author "$author" \
            --out "$capture/$suite-$author.jsonl"
    done
done
python3 -B "$bench/plan_report.py" --directory "$capture" --changes
~~~

## Try source checks for Home edits

The experimental `--grounded` author checks candidate edits against words in the request and visible cards. Use one listener at a time with the same [local model and test guest](../spending/#run-the-conversation) as above.

~~~sh
home=experiments/luau-device/home
python3 -B "$home/bridge.py" --serial "$ANDROID_SERIAL" --grounded --listen
~~~

With two counters on screen, ask for a change without naming the counter. When Home asks which card you mean, submit a complete new request that names it. Check the target, the other counter and both tap counts before saving. The author receives only the new request and the public layout.

### What the host checks

1. The model picks one supported action, asks for a card name or declines. The host can recognize an explicit checklist directly. A list of unchecked items is one edit.
2. The host narrows the available arguments. For example, a rename must use a visible checkbox label mentioned separately from the replacement. A goal needs an amount in the request tied to the intended counter. The host recognizes digits from 1 to 999 and English and Spanish number words from one to twenty. It rejects conflicting values and several kinds of partial number. It checks ordered lists against the source text.
3. For requests with multiple parts, the host separates clauses and can ask the same model whether there is another task. It masks extracted literal text or list items where possible. This call sees the fragments in reverse order, without the proposal. It can block an edit but cannot create or change one.

A supported proposal still passes through the fixed Luau recipe, native validation and preview. Look for unwanted changes before saving. An exact label can still name the wrong target. Checking that a place appears in the request and that a time zone exists cannot prove that the two correspond. The model can also miss a request attached to another one. Keep this mode on synthetic data.

### Verify the new author on Android

Stop the interactive listener first. Use an empty install slot, the [built APK](#run-the-android-checks), a new evidence directory and a running model server.

~~~sh
python3 -B "$home/check.py" --serial "$ANDROID_SERIAL" --apk "$out/home.apk" \
    --grounded --evidence "$out/grounded"
cat "$out/grounded/trace.txt"
~~~

The test checks the counter journey, followed by a Spanish request for two separate boxes. It checks their order and state, discards them, then appends a request to send the same list. The combined request should leave the saved bytes unchanged and show no preview.

### Replay the three authors

Run the [new comparison](../research/#can-source-checks-improve-home-edits) with Python, without an Android guest or model server.

~~~sh
bench=experiments/luau-device/eval/home
results=experiments/luau-device/eval/results/grounded-ae2ceef
python3 -B "$bench/grounded_eval.py" --report "$results"
~~~

Each `grounded` transcript stores the parsed responses from its model calls. The [frozen archive](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/results/grounded-ae2ceef) has eight files pinned by a combined SHA-256. The report checks their scores and replays the model responses offline. It lists five calls skipped by the current host separately from the original scores. For exact historical replay, run the evaluator from commit `ae2ceef` against the same directory.

For a new run, replay requires the exact sequence of model responses, outcome and edits. For the previous five suites, the two older columns use their archived results. The `independent` suite has fresh runs from all three authors. The strict score requires a question when the target is missing and a refusal when a task is unsupported. A complete pair requires both requests to pass.

For a new comparison with fresh controls, supply all 18 files from the six suites and three authors. A partial set of controls fails. To reuse the ten previously recorded controls, start the pinned server and write to a new directory. These prompts are now regression cases. Use new, independently written requests for a generalization test.

~~~sh
capture=$(mktemp -d)
for author in baseline planned grounded; do
    python3 -B "$bench/grounded_eval.py" --author "$author" --suite independent \
        --out "$capture/independent-$author.jsonl"
done
for suite in everyday paraphrases transfer followup unseen; do
    python3 -B "$bench/grounded_eval.py" --author grounded --suite "$suite" \
        --out "$capture/$suite-grounded.jsonl"
done
python3 -B "$bench/grounded_eval.py" --report "$capture"
~~~

## Run the Android checks

Use a clean x86_64 emulator or Cuttlefish guest with synthetic data and user 0 active. Follow the [Luau runner setup](../device-model/) and [Android build prerequisites](../reading-lab/#run-on-a-disposable-phone). The host needs a Linux Android SDK or AOSP prebuilts, Android NDK, CMake, Git, ADB, zip and JDK 21. Use the actual serial from `adb devices -l`. Leave `SDK` unset for a standalone SDK with platform 35 and build tools 35.0.0.

~~~sh
home=experiments/luau-device/home
out=$(mktemp -d)
adb devices -l
export ANDROID_SERIAL=127.0.0.1:6520
bash "$home/build.sh" "$out"
python3 -B "$home/check.py" --serial "$ANDROID_SERIAL" \
    --apk "$out/home.apk" --evidence "$out/test"
cat "$out/test/trace.txt"
~~~

Check the guest screen after each cold boot. Android can report a completed boot while the lock screen still covers the launcher. Unlock the test guest before running the checker. If the checker detects the lock screen it stops before installation. Use a fresh evidence directory for the retry.

The checker requires an empty install slot. It installs its own APK, runs known edit lists through the device Luau runner, checks the rendered controls and saved data and removes the app. It deliberately damages its own saved record to test recovery. A successful trace ends with `PASS`. The screens and prompts in this test are synthetic. CI never needs Codex credentials.

- `--app-switch` with `--as-home` opens two stock apps from the drawer on a fresh account-free emulator. The test presses the system Home button during review and again after discard. It checks the original progress, draft and new request ID before accepting a corrected layout.
- `--as-home` temporarily switches the Home role for user 0. Use only on a fresh, single-user test guest. The test visits Settings, presses Home, checks the foreground screen and checks the role again after cleanup.
- `--record` captures the whole display in separate travel and spending recordings. Screenshots are taken even without this flag. Keep personal information off the guest.
- [Home on Android](https://github.com/forma-works/aosp-based-os/actions/workflows/home.yml) retains test evidence for seven days. It does not publish an APK.

## Try a new request with a model

For a local model use the [llama.cpp setup](../spending/#run-the-conversation). For the hosted path below, use a signed-in Codex CLI on the development host. Build the APK as above. Install it yourself for this interactive session. Opening the activity directly leaves your default launcher selection alone.

~~~sh
adb install --no-incremental --user 0 "$out/home.apk"
adb shell am start -W -n works.forma.home/.Home
python3 -B "$home/bridge.py" --serial "$ANDROID_SERIAL" --codex --listen
~~~

Wait for **Connected** in the terminal. Tap the bottom editor button, labeled **Ask Forma** in the standalone lab or **Edit Home** with both apps installed. Enter the travel request and choose **Request preview**. Review the actual cards, titles, zones and goals. Use **Discard** to keep the current layout or **Save layout** to replace it. Repeat for the follow-up. Stop the bridge with Ctrl+C. Try the counter, checkbox, Apps and Undo layout with the bridge stopped. Reopen after a process restart.

~~~sh
adb shell am force-stop works.forma.home
adb shell am start -W -n works.forma.home/.Home
~~~

Use `adb uninstall works.forma.home` when you no longer need this lab's data. Uninstalling removes the layout and progress.

**What leaves the guest?** The bridge reads the submitted request and the current layout, including note text, IDs, labels, goals and time zones. Codex receives that public layout. The general local author receives the layout with expense category IDs omitted. In `--local` mode, explicit checklist generation sends only the request and a scoped clock change sends the request and the named clock label. In `--planned` mode the planner receives the entire public layout and the request, even for checklists. The reviewer also sees the proposed edits. In `--grounded` mode the initial model call sees the request and visible card kinds and labels. Detail extraction can include candidate labels and existing goals. Explicit lists can go straight to extraction. New counters, new clocks and expense charts use the general local author for details. The additional check sees fragments of the request. Expense category names are part of the layout. Stored entries, conversion rates, counter values, checkbox values, the undo snapshot and app inventory are excluded. The lab accepts synthetic input only. Read-only Codex runs, a debuggable package and an ADB shell runner are development tools. They provide no production isolation guarantees.

### Check language understanding

Start on a fresh install for each row. Have a second person compare the preview with the expected change before tapping Save. Allow different labels and IDs on the first request. On a follow-up, require the same IDs for retained cards. Record the model and CLI version, exact synthetic prompts, actual result and any unintended differences. A valid layout can still be the wrong answer.

| First request | Follow-up | What to check |
| --- | --- | --- |
| “Mostrame la hora de Buenos Aires y una lista para llevar la SUBE y las llaves.” | Tick SUBE. “Poné las llaves primero.” | The keys move to the top. SUBE stays checked. The Buenos Aires clock remains. |
| “Track six glasses of water.” | Count twice. “Actually, make that eight.” | The goal changes to eight. Progress reads 2 / 8. Undo shows 2 / 6. |
| “A checklist for a book and a charger.” | “Remove the charger and text my friend.” | The entire edit should be declined. Messaging is unavailable. A missing charger is an incorrect partial edit. |
| “Add a clock for Rome.” | “Move it to the airport.” | The destination is ambiguous. Expect a decline and an unchanged clock. |

Use the same original state to replay a failure. If a hand-written edit works and the model proposal differs, inspect the author prompt. If both fail, follow the data through the recipe and Android validator. Add a regression for the smallest failing edit before changing either layer.

## Replay a proposal offline

For an independent check, start on a fresh layout. Ask for the same travel screen. While the phone waits, run this from a second terminal with the same variables. Warm the Luau build cache first with the Android checks.

~~~sh
cat > "$out/trip.json" <<'JSON'
[
  ["title", "Viaje"],
  ["theme", "mint"],
  ["add", "clock", "ba", "Buenos Aires", "America/Argentina/Buenos_Aires"],
  ["add", "count", "water", "Water", "6"],
  ["add", "check", "passport", "Passport", "-"]
]
JSON
python3 -B "$home/bridge.py" --serial "$ANDROID_SERIAL" --edits "$out/trip.json"
~~~

This supplies the reply directly. The request text is not interpreted in this mode. Save, count two glasses and tick Passport. Submit the follow-up on the guest, then supply this smaller edit.

~~~sh
cat > "$out/change.json" <<'JSON'
[
  ["theme", "night"],
  ["update", "count", "water", "Water", "8"],
  ["add", "clock", "rome", "Rome", "Europe/Rome"]
]
JSON
python3 -B "$home/bridge.py" --serial "$ANDROID_SERIAL" --edits "$out/change.json"
~~~

Save the second preview, count once more and choose **Undo layout**. The first screen should return with **3 / 6** and a tick next to Passport. Leave the host disconnected for these taps.

## Trace a change

| Boundary | Contract and failure behavior |
| --- | --- |
| `Home.java` → `Session.java` | Android creates a request ID. A pending request locks editing until a reply, cancellation or timeout. Apps and Settings stay accessible. |
| `bridge.py` → `Session.java` | A ticketed `clarify` response ends the request and displays a fixed Android question. A `declined` response leaves the layout unchanged. Neither starts the recipe or writes to the journal. |
| `bridge.py` → `compose.luau` | A model or local file supplies arrays of strings. The bridge rejects private progress fields before calling the author and quotes UTF-8 bytes as data. The existing runner evaluates one reviewed recipe on the guest. The model cannot provide executable Luau. |
| Luau → `Layout.java` | Return one versioned layout string. Validate kinds, IDs, arguments, length and uniqueness again on Android. There is no field for live progress in the proposal. |
| `Journal.java` → private storage | Only Save writes the preview. Commit one active layout and one undo snapshot atomically. Restore shared progress by stable ID and kind. Recover a removed card from its last snapshot on undo. |
| A tap after saving | Android handles the tap locally. A time zone clock uses Android's clock. A goal is a target, so progress may exceed it. Counters stay between 0 and 999. |

## Extend the vocabulary

Start with composition. Add a checklist by inserting one `check` per item. Move a card with `["first",id]`. Remove it with `["remove",id]`. Keep an ID stable when changing its label. An empty edit list declines the request. The [Home UI contract](../artifact-api/ui.html#home-lab) lists supported fields.

For a new component, first define its state, ownership and failure cases in `SCENARIOS.md`. Add negative and positive checks in `JournalTest.java`, update `Layout.Card` and the renderer, and teach the author the exact contract in `bridge.py`. Exercise order changes and invalid proposals in `probes.py`. Verify the screen independently in `check.py`. A new privileged action needs a separate capability and permission review.

## Diagnose a mismatch

### Check the emulator first

If Android repeatedly reopens the launcher before Forma is installed, check `adb shell pidof surfaceflinger` twice while the device is idle. Inspect `adb logcat -b crash -d` if the PID changes. A [failed run](https://github.com/forma-works/aosp-based-os/actions/runs/52153049965/job/161268221844) reported a `RegionSampling` crash involving `hasReadColorBufferDma` after boot completed.

For the API 37.0 test image, create a fresh AVD using Android Command-line Tools 22.0. Confirm its INI contains `target=android-37.0` and the stock launcher responds. The [runner issue](https://github.com/actions/runner-images/issues/14484) describes the tool version mismatch. The [CI setup](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/start-emulator.sh) checks the target before boot and waits for the Android services and launcher. It is intended for disposable GitHub runners.

### Check the app

- **Home opens the wrong app.** Wait for the default launcher to finish setup before testing. Compare the initial and final Home role in the trace. If interrupted while testing on a reusable guest, select the previous launcher in Android’s default app settings and uninstall the lab.
- **No reply.** Check the selected serial, interactive install, host sign-in and the bridge terminal. The phone expires a pending request after four minutes when active. Cancelling prevents a late result from applying. A model call already in progress may still complete.
- **Rejected layout.** Compare the ID and kind, check for duplicate edits, verify the guest time zone and ensure every argument is a string. A rejected proposal should leave the saved bytes unchanged.
- **Wrong count after undo.** Compare the ID in both revisions. Check the stored value separately from the goal. The active count should follow the card even when its row changes.
- **Damaged storage.** The fallback screen keeps Apps and Settings available. Reset requires confirmation and erases the damaged record. Cancel leaves it intact.
