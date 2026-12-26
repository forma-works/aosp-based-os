# Does Android know when the new chat is ready?

Read [the developer chapter](https://forma-works.github.io/aosp-based-os/chat-readiness/) and [the measurement plan](PLAN.md). This is evaluation tooling. No production service, permission, platform API or Luau operation changed.

## Follow one switch

1. [Courier 9](../courier/Courier.java) is the original delayed chat fixture. [Twins](Twins.java) is a second standalone app with pairs of equally named conversations. It calls Activity.setLocusContext at navigation in both the ready and the delayed case. The latter half also sets a state description on the count. Real apps choose what to expose.
2. [Reader](Reader.java) is an Android instrumentation APK targeting its own package, signed separately. It uses UiAutomation on a disposable test guest. A real injected touch changes the navigation control. After that change it waits for 500 ms of event silence, reads the count, waits at least 650 ms and reads again. A later checkpoint verifies eventual values. It refreshes the accessibility node and compares a fingerprint of pixels within that node's bounds. No screenshots are saved. It never uses the app's fields, code, network or storage.
3. [The evaluator](audit.py) compares that evidence to the schedule. It checks every before, early and late value, rejects missed timing windows and compares wait strategies separately. The early observation is scored against the intended binding, even when a value happens to be plausible. An array hash is a compact rendering comparison with possible collisions. Two samples do not demonstrate continuous stability. Event counts come from the observer callback, not every internal redraw.
4. [The recorded run](trace/observations.json) contains synthetic counts, times, Android window IDs, cumulative accessibility event counts since the tap, state descriptions and pixel fingerprints. Times are milliseconds since just before the tap. The before checkpoint uses its own start. Only the evaluator knows the delay. The observer never reads a locus from the system. The app code establishes when it announces one.

## Verify or rerun

From the repository root, verify recorded results offline with Python 3.

~~~sh
e=experiments/luau-device/readiness
python3 -B "$e/audit.py"
~~~

For fresh evidence, use an unlocked disposable x86_64 Cuttlefish guest with only synthetic content and none of the three packages installed. Use a Linux host with Python 3, JDK 21, zip, adb and AOSP SDK prebuilts. Set ANDROID_SERIAL to the test device. Run from the repository root.

~~~sh
e=experiments/luau-device/readiness
export SDK="$HOME/aosp/prebuilts/sdk"
out=$(mktemp -d)
bash "$e/../courier/build.sh" "$out/apks" --lag
bash "$e/build.sh" "$out/apks"
python3 -B "$e/collect.py" --serial "$ANDROID_SERIAL" "$out/apks" "$out/run"
python3 -B "$e/audit.py" "$out/run/observations.json"
~~~

[The collector](collect.py) installs only the three test APKs and uninstalls its installations at exit. UiAutomation has broad test privileges. Do not run this on a personal device or retarget it at private conversations. A failed assertion, missing sample or timeout invalidates the run. Compare decisions across runs, allowing window numbers, event counts, fingerprints and times to vary.

## Check when Android receives the context

[locus.py](locus.py) uses a separate pass over the first four Twins switches. On the disposable guest it counts only LOCUS_ID_SET records for example.twins from the usage service dump. It does not collect identifiers. It checks for a new event by the first observation and compares the count again after the refresh. A release-specific diagnostic dump is suitable for a lab check. A production integration would need separate authorization, a live source of current identity and a reason to trust it. The shell's aggregate count cannot supply those.

~~~sh
python3 -B "$e/locus.py"
python3 -B "$e/locus.py" --serial "$ANDROID_SERIAL" --apk "$out/apks/Twins.apk" --out "$out/locus.json"
~~~

The first command audits [the saved comparison](trace/locus.json) offline. The second uses the same clean guest and APK build as above. Run it after the first experiment has finished uninstalling its packages.
