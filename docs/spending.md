---
layout: guide
title: Build a trip expense tracker
nav_title: Expense tracker
nav_order: 25
permalink: /spending/
---

# Build a trip expense tracker

> “Track peso expenses by Food and Transit.”

Save the proposed chart. Add ARS 1,800 in cash for food and ARS 2,700 by card for transit. For this example enter **1500** under **Set rate**. The number is invented for the test. Then ask for a different view.

> “Show euros by payment and add Lodging.”

<div class="fixture-pair">
  <figure>
    <img width="468" height="1040" src="../assets/spending-split.png" alt="Expense chart in pesos, with 1,800 for food and 2,700 for transit">
    <figcaption>Two purchases grouped by category</figcaption>
  </figure>
  <figure>
    <img width="468" height="1040" src="../assets/spending-converted.png" alt="Android preview in euros, showing 1.20 in cash and 1.80 by card">
    <figcaption>Same purchases grouped by payment method</figcaption>
  </figure>
</div>

Look for **EUR 3.00**, with EUR 1.20 in cash and EUR 1.80 by card. Save and enter a third purchase of ARS 750 for lodging. Close and reopen the launcher. **Undo layout** should restore the peso chart with all ARS 5,250 intact. **Undo expense** asks for confirmation before removing the last purchase.

The [Home lab](../home-lab/) runs on a disposable Android guest. Use synthetic data. Android owns the expense list and form. The author can change the view, including its labels and grouping. It cannot read a receipt, pay someone or enter a purchase. The display language of the native controls is English.

## Run the conversation

Set up the [Android prerequisites](../home-lab/#run-the-android-checks). For this interactive session, start from an unused install slot and use the same serial throughout. Set `ANDROID_NDK_HOME` and `ANDROID_SERIAL` first. The following commands run on an x86_64 Linux development host with a local llama.cpp server listening on loopback port 18085. Use a tool-free model that supports JSON schema output.

~~~sh
home=experiments/luau-device/home
out=$(mktemp -d)
bash "$home/build.sh" "$out"
adb -s "$ANDROID_SERIAL" install --no-incremental --user 0 "$out/home.apk"
adb -s "$ANDROID_SERIAL" shell am start -W -n works.forma.home/.Home
python3 -B "$home/bridge.py" --serial "$ANDROID_SERIAL" --local --listen
~~~

Type each request on the guest using **Ask Forma**. Verify the first preview before saving. Keep the bridge running for the follow-up. Stop it and test the form, history and both undo controls. Uninstalling with `adb -s "$ANDROID_SERIAL" uninstall works.forma.home` erases the entire lab, including its local entries.

### Run without an existing server

The [local conversation workflow](https://github.com/forma-works/aosp-based-os/actions/workflows/local-author.yml) uses a pinned Linux llama.cpp release and Qwen3 4B weights. The [runner script](https://github.com/forma-works/aosp-based-os/blob/main/experiments/luau-device/home/run-local.sh) downloads and checks both files, starts the server on the development host and stops it after the command exits. Use the script on a fresh Linux runner with space for the 2.5 GB model. The real model runs outside Android. The Android app has no network permission.

Run this alternative on a clean guest, **before** installing the interactive app. Build the APK as above. The checker installs and removes it. Use a fresh output directory for each run.

~~~sh
export RUNNER_TEMP=$(mktemp -d)
bash "$home/run-local.sh" python3 -B "$home/check.py" \
    --serial "$ANDROID_SERIAL" --apk "$out/home.apk" \
    --evidence "$out/live" --live --record
cat "$out/live/trace.txt"
~~~

The live check runs only the spending scenario. Its final request combines a daily chart with sending an email. Look for `PASS mixed-request` in the trace. The screen must offer no partial preview and both the layout and the expense file must stay byte-for-byte identical. Omitting `--live` and the server wrapper runs the full Home regression with fixed author replies. The fixed path also checks removal, restore and recovery from damaged storage. Both paths use the same Luau program and native validator. No model is needed for routine taps.

## Replay just one edit

When model output looks wrong, stop the listener. Start a request on the guest and pass a known reply with the [offline replay command](../home-lab/#replay-a-proposal-offline). For a blank screen, use this edit list.

~~~json
[["add","ledger","trip","Trip expenses","ARS|category|food:Food,ride:Transit"]]
~~~

Save that preview first. Then send a second request and replay this reply.

~~~json
[["update","ledger","trip","Trip expenses","EUR|payment|food:Food,ride:Transit,hotel:Lodging"]]
~~~

A label is editable. The ID identifies the category. Rename `food:Food` to `food:Meals` to regroup earlier purchases under Meals. Removing the category takes it out of the form. Its earlier purchases remain in totals under an archived label. Reusing an ID links earlier entries to that category.

## Change a category without losing its history

The local author returns one action per request. A single expense action can change the currency and grouping and add categories together. The model describes the change. The bridge constructs the complete operation for the Luau recipe. For an existing ledger the following action keeps its ID, all category IDs and their labels.

~~~json
{"action":"expenses","currency":"EUR","group":"payment","add":["Lodging"]}
~~~

Use `keep` for an unchanged currency or grouping. An empty `add` list preserves existing categories. To rename Food, supply a separate action.

~~~json
{"action":"rename","old":"Food","new":"Meals"}
~~~

Try substituting a name that already exists. The bridge should reject the edit. To add another report option, define the field and default in `Ledger.ViewSpec`, test grouping on the same book, add it to `local_model.py` and the Codex instructions, then compare both paths on the device. Keep arithmetic and the authority to change records in the native host.

### Which proposals does the local bridge decline?

After the model proposes an action, the bridge checks it against the request. It can discard the proposal. It cannot substitute its own edit. The check looks for English and Spanish commands such as sending a message alongside a layout edit, money amounts or requests for another ledger in an expense edit, and attempts to move a card first without naming the target. For a unique card the kind can identify it. Try “Move the clock first” with one clock, then try “Move it there”.

These wording checks can miss paraphrases or decline a valid request. They apply only to the local author. Keep the native validation, preview and owner approval in place. The local model receives the submitted request before this check runs. For expense edits it also receives the public layout.

## Follow an expense through the code

| File in the [launcher source](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/home) | Responsibility |
| --- | --- |
| `local_model.py` and `bridge.py` | Send a submitted request and public layout to the selected author. Never include the private book. |
| `compose.luau` and `Layout.java` | Apply ordered operations, then reject an invalid view or multiple ledgers. |
| `ExpenseView.java` | Draw the chart and collect a positive peso amount, category and payment method. |
| `Ledger.java` | Store the local date, original amount, category ID, original label and payment method. Compute independent reports. |
| `Session.java` | Serialize writes on the worker. Check the active card and snapshot. Publish new state only after the write succeeds. |
| `Journal.java` | Store the approved layout and previous layout separately from the expense record. |

**Storage.** One lab installation owns one list with up to 250 entries. Hiding or removing the card keeps the list. A newly saved ledger card shows the same list. Layout reset cannot clear it. A damaged list remains untouched and disables expense actions. Uninstalling the lab erases both records.

**Conversion.** Enter positive values without thousands separators. A comma or period is a decimal mark. Use at most two fractional digits for pesos and four for the rate in ARS per EUR. Without a rate, a euro view shows pesos and explains how to set one. Changing the rate revalues every entry. Each conversion rounds half up to euro cents before summing, so group totals add up. No historical or live exchange feed is involved.

**Disclosure.** For expense requests the model sees the prompt and the current layout, including notes, card IDs, category names, currency and grouping. The local adapter omits category IDs. The Codex adapter includes them. A typed request can disclose anything the person puts in it. The bridge excludes the stored rate, individual entries, dates, totals, payment choices and prior layout. Synthetic CI traces, videos and screenshots can still show the test data.

## Evaluate a change to the author

The [bilingual benchmark](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/home) has 25 intents with two English and two Argentine Spanish phrasings each. Every case gets a fresh context. Follow-ups include an existing screen. A request to send money or read the expense list should produce an empty edit list.

~~~sh
bench=experiments/luau-device/eval/home
python3 -B "$bench/test_scores.py"
python3 -B "$bench/evaluate.py" --out "$out/trials.jsonl"
~~~

Compare with the [recorded results and failure cases](../research/#expense-tracker-checks). The second command requires the local server. Add `--limit 8` for a short run. Each row is written immediately, so an interrupted run retains completed trials. A green benchmark job means the evaluation completed. Read its score and the per-request file to assess the model. Inspect each mismatch before changing the prompt or scoring rule. The scorer expects a single minimal change and checks fields such as stable IDs, grouping and preserved categories. It can reject a useful alternative wording. It measures the reply against this contract. The device test separately verifies what actually appears on Android.

### Check an edit against a similar request that must leave Home alone

The optional paired suite contains six pairs per language. Each pair uses the same starting layout. For example, a request to change the water goal to eight can be fulfilled. Asking for the same change *and* the current private count must leave Home unchanged. Check both outcomes. Declining everything would pass only half of this suite.

~~~sh
python3 -B "$bench/evaluate.py" --pairs --out "$out/pairs.jsonl"
~~~

Use a new output path for each author revision. Compare the resulting files with `python3 -B experiments/luau-device/eval/compare_home.py --pairs before.jsonl after.jsonl`. The comparison checks prompt identity, order and score against the paired suite. The `Both correct` line counts a pair only when both the edit and the no-edit response succeed in the same language. Leave out `--pairs` for the original 100 requests. The two suites have different proportions of requests that need no change, so report their scores separately.

### Replay proposal review without a model

Use the unfiltered synthetic replies from December 31 as input. The first command shows what the local review would have changed on the original 100 requests. The second compares two fresh model runs of the paired suite. Add `--review` to a single baseline file to simulate the filter, or supply two files to compare actual runs. Errors remain failures in either mode.

~~~sh
suite=experiments/luau-device/eval
results="$suite/results"
python3 -B "$suite/compare_home.py" --review "$results/home-31b112a.jsonl"
python3 -B "$suite/compare_home.py" --pairs \
    "$results/pairs-31b112a.jsonl" "$results/pairs-87cb64b.jsonl"
~~~

### Check the recorded scores offline

Use the [stored synthetic replies](https://github.com/forma-works/aosp-based-os/tree/main/experiments/luau-device/eval/results) to compare changes without Android or a model download. Run from the repository root.

~~~sh
suite=experiments/luau-device/eval
results="$suite/results"
python3 -B -m unittest discover -s "$suite" -p 'test_*.py'
python3 -B "$suite/compare_home.py" --partial-baseline \
    "$results/home-0980df6.jsonl" "$results/home-dcf7ce7.jsonl"
python3 -B "$suite/compare_home.py" \
    "$results/home-dcf7ce7.jsonl" "$results/home-72b4aa7.jsonl"
~~~

The offline tests exercise the comparison tool and every combination of currency and grouping on all 120 orderings of five example categories. They also cover requests to keep a setting unchanged. A change to the view must preserve every category ID, spelling and position.

The first run stopped after 44 requests. The comparison uses those same 44 requests in both files. Look for an increase from 4 to 25 correct replies and two regressions. The second comparison uses two complete runs. Look for an increase from 59 to 91 correct replies, with five regressions. The tool checks the prompt, order and recorded score against the current suite, then lists every prompt that gained or lost a match. Keep the prompt set and scorer fixed while comparing model changes.

To improve a missing action, inspect the failed row. Check `EXAMPLES` in `local_model.py` and try compiling the intended action with a small public layout in `test_bridge.py`. Use a different example from the test prompt. Run the tests and the model benchmark again, then inspect regressions before relying on a higher total. Finish with the device checks. A correct edit can still reveal a bug in the native view.
