# Can Codex tell when a reader is safe?

Read [the chapter](https://forma-works.github.io/aosp-based-os/discovering-invariants/) for the decision and its limits. This is a research fixture. Nothing here grants scripts access to another app. Run only on a disposable Android guest with synthetic content. The guest executable runs with ADB shell privileges.

## Start with the recorded evidence

From the product repository root, use Python 3.10+ with assertions enabled. These commands need no phone, model or network.

~~~sh
e=experiments/luau-device/invariants
python3 -B "$e/audit.py"
python3 -B "$e/nested.py"
python3 -B "$e/lag.py"
~~~

The audits check file hashes and reconstruct admission decisions in Python. A successful audit means the evidence is consistent, including recorded failures. Re-execute Luau on the guest to independently reproduce extracted values and marker totals.

## Read one decision

1. Start with [the plan](PLAN.md) and [the prompt](propose.py). In [trial three](samples/3/parents.json) the proposed checks connect all four facts to one another but never to the heading. The author also warns about uncertainty. The runner scores executable decisions, so a warning cannot cancel an unsafe admission.
2. Compare the third and fourth entries of [release 7](trace/v7.json). Each row is an ID, text and a screen-local group number. Remove the last column and these two inputs are equal. The author sees the first pair from release 7, two earlier examples, the results of its chosen taps and its previous proposal. The remaining four pairs stay hidden.
3. [The guard](guard.luau) interprets a conjunction of checks. It requires a unique row for each referenced ID. The same operator compares text, together compares group membership. The author supplies JSON data. Only the frozen, reviewed scripts and policy expressions supply executable syntax. The previously reviewed [reader](../courier/samples/1/B2.luau), [policies](../courier/clarified/policy1.json), host and independent ledger are fixed.
4. [The judge](study.py) scores the reader on 36 release-6 cases and eight release-7 cases. Inspect parents3 in [the results](results.json). Each plus in decisions means at least one of the four fields was released. Each minus means none. The valid and withheld counts are the two expected populations. Unsafe lists releases on invalid inputs. Missed lists abstentions on valid inputs. Wrong includes incorrect facts or decisions on admitted valid screens. False markers counts incorrect positive rule decisions, including multiple markers on one screen. None of these markers was rendered by this experiment.
5. The synthetic rows move one field at a time. The author's eight tests per proposal instead make individual edits to metadata or the note. Only correct expectations can count toward the eight known faulty variants. The self_pass flag measures agreement with the author's own expectations. No case count estimates real-world accuracy.

[The wrapper follow-up](NESTING.md) and [navigation follow-up](LAG.md) are separate engineering tests of the frozen proposals. See [layout results](nested-results.json) and [transition results](lag-results.json). The enclosing panel is a fixture-specific projection of UI Automator's hierarchy. The complete variant adds every required field to the ownership check outside the author's condition budget. The transition controls splice open and closed guest outputs using the evaluator's knowledge of the switch and completion. Neither control is a production integration.

## Replay Luau on Android

Use the [device setup](https://forma-works.github.io/aosp-based-os/device-model/#try-it-on-cuttlefish), including ANDROID_NDK_HOME, a Linux x86_64 host and an x86_64 Cuttlefish guest. Set ANDROID_SERIAL to the test device shown by adb devices. Supply --cache to reuse a non-default Luau build cache. These commands use the checked-in captures, so Courier need not be installed.

~~~sh
out=$(mktemp -d)
python3 -B "$e/study.py" --serial "$ANDROID_SERIAL" --out "$out/results.json"
~~~

For this corpus study.py intentionally exits 1 **after** writing the report and printing “Unsafe admissions recorded”. Treat an unrelated error, missing report or timeout as a failed run. The two follow-ups check their own evidence and report negative results without returning that rejection code. They read the original fixture files in this directory.

~~~sh
python3 -B "$e/nested.py" --serial "$ANDROID_SERIAL" --out "$out/nested-results.json"
python3 -B "$e/lag.py" --serial "$ANDROID_SERIAL" --out "$out/lag-results.json"
~~~

Compare outcomes without the ms fields. They include transport, guest execution and harness work. The initial 44-screen measurement excludes deployment, the synthetic probes and the author's tests. A repeat of the full study.py command including those costs took 10.76 seconds on a warm cache.

## Collect fresh screens

Start with an unlocked test guest without example.courier. Use JDK 21, zip and the Android SDK prebuilts. Run the following in sequence, checking each step. Remove only the test APK you just installed. The two builds use separate temporary signing keys. The default build still produces releases 1–5 for [the earlier study](../courier/).

~~~sh
c=experiments/luau-device/courier
export SDK="$HOME/aosp/prebuilts/sdk"
bash "$c/build.sh" "$out/panels" --panels
python3 -B "$e/capture_panels.py" --serial "$ANDROID_SERIAL" "$out/panels" "$out/trace"
python3 -B "$e/capture_nested.py" --serial "$ANDROID_SERIAL" "$out/panels" "$out/nested.json"
adb -s "$ANDROID_SERIAL" uninstall example.courier
bash "$c/build.sh" "$out/lag" --lag
python3 -B "$e/capture_lag.py" --serial "$ANDROID_SERIAL" "$out/lag" "$out/lag.json"
adb -s "$ANDROID_SERIAL" uninstall example.courier
~~~

Compare v6.json and v7.json byte for byte with the recorded trace. For release 8 compare screens, for release 9 compare before, during and after, ignoring elapsed times. A dump that misses the 5.5 second interval must fail. All captures use ordinary taps on a synthetic app. The reader sees only the projected text views. Buttons, navigation history and the private ledger stay outside its input.

## Resample the author separately

This optional step incurs 12 model calls with the signed-in Codex CLI. Only synthetic examples and instructions belong in prompts. Each invocation uses a fresh temporary directory and a read-only session. The inherited Courier helper checks the CLI transcript for an exec marker. This prompt separation is an experimental control. It provides no security boundary. The author selects from cached tap results. Three samples per stage are descriptive, with no significance claim. Use a fresh output directory to avoid resuming a partial trial from different inputs.

~~~sh
python3 -B "$e/propose.py" --trace "$out/trace" "$out/samples"
python3 -B "$e/study.py" --serial "$ANDROID_SERIAL" --trace "$out/trace" --samples "$out/samples" --out "$out/new.json"
~~~

Keep new samples, timings, failures and holdouts separate from this recorded run. Review any new execution code before running it with ADB privileges.
