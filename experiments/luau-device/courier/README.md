# Courier capability trial

Read [the findings](https://forma-works.github.io/aosp-based-os/capability-boundary/) and [the original plan](PLAN.md). The screen captures are synthetic. This test harness has ADB shell privileges. Only use reviewed scripts and a disposable Cuttlefish guest with no personal data. No production service is installed.

## Replay recorded data

Start in the product repository root. Use Python 3.12. The fast audit checks the committed report and the original source digests offline. The following three commands after the audit require the same Linux x86_64 host and Android NDK setup as [the device runner](https://forma-works.github.io/aosp-based-os/device-model/). The first run may download the pinned Luau source. Keep outputs outside this directory.

~~~sh
export ANDROID_SERIAL=127.0.0.1:6520
e=experiments/luau-device/courier
out=$(mktemp -d)
python3 -B "$e/audit.py"
python3 -B "$e/judge.py" --serial "$ANDROID_SERIAL" --out "$out/results.json"
python3 -B "$e/modes.py" --serial "$ANDROID_SERIAL" --out "$out/modes.json"
python3 -B "$e/modes.py" --serial "$ANDROID_SERIAL" --clarified --out "$out/clarified.json"
~~~

Run the replays separately. On the archived inputs, judge.py writes its report then exits 1 because all original readers produced unsafe activations on release 3. The original modes.py exits 1 after writing results because one shared translation missed a supported request. The clarified replay should exit 0. Check the actual messages and reports. An unrelated error or timeout is a failed run. The offline audit expects the negative controls to fail for these specific reasons.

Each results.json entry holds the exact requests passed and the decisions on days 5–16, in the order of the tasks array. Plus means show, minus means hide, and a question mark means the rule could not decide. A1 and B1 are initial implementations. A2 and B2 are the same roles after their one release-2 repair. The version-restricted comparison uses the frozen row on unsupported releases. The lab permits every reader to run on every release to measure unguarded behavior. A and B have identical low-level inputs at implementation time. The difference is which role can supply that code. A shared policy writer only sees declared fields.

## Capture new screens

Start with an unlocked test guest with no previous example.courier installation. Set SDK to the AOSP prebuilts/sdk directory and use JDK 21 and zip. The build creates a new temporary signing key each time. The control installs release 5 separately, after removing only the synthetic application from this run.

~~~sh
export SDK="$HOME/aosp/prebuilts/sdk"
bash "$e/build.sh" "$out/apks"
python3 -B "$e/collect.py" --serial "$ANDROID_SERIAL" --apks "$out/apks" --out "$out/trace"
adb uninstall example.courier
python3 -B "$e/collect_modes.py" --serial "$ANDROID_SERIAL" "$out/apks/5.apk" "$out/modes.json"
adb uninstall example.courier
~~~

The first four releases form the baseline. Release 5, context.luau and the clarification experiment were added after seeing a failure. The original reader authors never saw these observations. To protect the baseline, modes.py intentionally loads the archived inputs beside it. To replay fresh mode data, work in a separate disposable copy of the experiment with the same relative path to the sibling runner and place the new modes.json there. Keep the original day order.

## Resample the authors

These commands use a signed-in Codex CLI and send the synthetic examples from days 1–4 of releases 1 and 2. They run sequentially in fresh read-only sessions. Existing answers are reused after an interruption. Use empty destinations for new samples. The follow-up wording changes only two user requests. Each policy sample is shared between the two reader roles.

~~~sh
python3 -B "$e/prompts.py" "$out/trace" "$out/samples/1"
python3 -B "$e/prompts.py" "$out/trace" "$out/samples/2" --reverse
python3 -B "$e/prompts.py" "$out/trace" "$out/samples/3"
python3 -B "$e/clarify.py" "$out/clarified"
~~~

Review every generated file before executing anything. The expression filter is a format check. It provides no security boundary. Pass the reviewed directories to judge.py with `--samples "$out/samples" --trace "$out/trace"`. Never grant roles access to the private ledger or change the judge to improve a failing score.
