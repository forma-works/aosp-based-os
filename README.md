# Forma Android development

Forma uses AOSP as its Android base and Cuttlefish as its virtual test device. This repository contains the product configuration, development tools and standalone Luau experiments.

## Architecture

The proposed design separates authoring from execution. A model helps the owner create an editable **artifact** containing an interface, state and event handlers. Luau runs the saved behavior locally. A native Android **host** owns the screen and validates requests before a service or app acts. Android remains the source of truth for permissions and active system state.

[Read the architecture guide](docs/architecture.md) to trace a reading routine through these components, understand how edits affect active sessions and identify which parts exist in the test hosts today.

## Choose a development task

| Task | Entry point | Verification |
| --- | --- | --- |
| Check a reader offline | [Recorded Android observations](docs/testing.md) | Compare unsafe and missed decisions |
| Run a script on a guest | [Luau runner](docs/device-model.md) | Match Android's model value |
| Add a host function | [Binding tutorial](docs/extend.md) | Compare with an independent Android read and reject invalid calls |
| Change a visible label | [UI fixture](docs/visible-change.md) | Check both labels and reset |
| Run a local model with Android | [Expense tracker](docs/spending.md) | Create a chart, refine the grouping and verify the original entries |
| Ask from any app | [Ask Forma](docs/ask.md) | Try a conversation on a Mac, then verify the same assistant on Android 17 |
| Build a customizable launcher | [Home lab](docs/home-lab.md) | Preview a dashboard, change its goal and undo without losing progress |
| Try the launcher remotely | [Private Android viewer](docs/home-lab.md#control-a-remote-phone) | Save a counter, tap twice and add a clock without losing progress |
| Plan the next agent capabilities | [Agent plan](docs/agent-plan.md) | Test one itinerary across Home, directions and a scheduled reminder |
| Test an edit during a session | [Reading lab](docs/reading-lab.md) | Compare the active deadline, next duration and a cancelled reply |
| Move a demo to Android | [Port Reading](docs/port-a-demo.md) | Separate presentation, input, authority and recovery |
| Edit the OS | [Platform workflow](docs/platform.md) | Preview a resource or deploy the affected module |
| Design a persistent routine | [Artifact API proposal](docs/artifact-api/index.md) | Define events, authority, failure and recovery before implementation |

## First check without a phone

Run from the root with Python 3. Both commands use synthetic traces and need no ADB connection, model key or Android build.

~~~sh
python3 -B experiments/luau-device/readiness/audit.py
python3 -B experiments/luau-device/readiness/locus.py
~~~

Expect five Courier switches and eight Twins switches. A passing audit reproduces the failure of stable labels to establish freshness. The second check verifies four announcements by the first observation. Change the evaluator only when you can explain the expected decisions independently of the reader.

## Source layout

- `experiments/luau-device/` contains standalone experiments. Start in `main.cpp` for VM lifetime, `device.cpp` for the read-only device table and `ui/` for the test activity. Only run reviewed fixtures on disposable guests. These tools run with shell privileges.
- `docs/` is the source for the [developer site](https://forma-works.github.io/aosp-based-os/). Edit the task guide alongside the implementation. Keep example commands relative to the repository root, preserve permalinks and distinguish proposed APIs from callable bindings. Put results and timings in the [research section](docs/research.md).
- `AndroidProducts.mk` registers the product. `aosp_os_cf.mk` inherits the stock phone. `default.xml` selects the component projects and Settings revision. `manifests/aosp-stock.xml` pins the upstream Android sources.

The setup below creates two folders on the Linux machine. The first,
`~/aosp-based-os`, is a clone of this repo so you can run the setup scripts.
The second, `~/aosp`, is where you download and build Android. Inside it,
`repo sync` puts a copy of this repo at `device/aosp_os/cuttlefish` so the
Android build can find our makefiles. The two folders under `~` are example
locations. The path inside the Android workspace comes from the manifest.

## Build and run Android

### 1. Set up the Linux machine

Use an x86-64 Ubuntu 24.04 machine with sudo, GitHub access to both private
project repos, and KVM, the Linux feature that runs the virtual phone. If Ubuntu itself
runs in a VM, enable nested virtualization. Our reference machine has 16 vCPUs,
about 62 GiB of RAM, and a 500 GiB disk.

```sh
git clone https://github.com/forma-works/aosp-based-os.git ~/aosp-based-os
~/aosp-based-os/scripts/aosp-setup.sh --host-only
~/aosp-based-os/scripts/aosp-tools.sh --cuttlefish-only
```

The first script installs the Android build dependencies and the `repo` tool.
The second builds and installs Google's Cuttlefish host software from a pinned
revision. Log out and back in so your account gets access to KVM.

### 2. Download the Android source

Start in an empty directory for Android. These commands download the code
and load the Ubuntu AppArmor profiles needed by the build and virtual phone.
Git needs HTTPS credentials that can read both the product and Settings
repos. If you already use GitHub CLI on the build VM, run
`gh auth setup-git` to make its credentials available to Git and `repo`.

```sh
export PATH="$HOME/.local/bin:$PATH"
mkdir -p ~/aosp
cd ~/aosp
repo init --partial-clone --no-use-superproject -u https://github.com/forma-works/aosp-based-os.git -b main
repo sync -c -j8
device/aosp_os/cuttlefish/scripts/install-apparmor-profiles.sh "$PWD"
```

### 3. Build and open the phone

`envsetup.sh` loads Android's build commands into your shell. `lunch` selects
our Cuttlefish phone in `userdebug` mode, a build with tools for debugging.
`m` builds the files the virtual phone will boot. The six-job limit helps
keep memory use within the reference machine's capacity.

```sh
cd ~/aosp
source build/envsetup.sh
lunch aosp_os_cf-aosp_current-userdebug
NINJA_ARGS=--local_jobs=6 m
```

After the build succeeds, start one virtual phone from the same shell.

```sh
launch_cvd --daemon --num_instances=1 --report_anonymous_usage_stats=n
```

Open [the phone screen](https://localhost:8443/) in a browser on the Linux
machine. If you're working over SSH, forward port `8443` to your computer and
open the same address there.

### 4. Check that it works

`adb` is the command-line tool for talking to Android. Wait until
`sys.boot_completed` prints `1`. The next two checks should print `userdebug`
and `AOSP OS Cuttlefish`. The last command runs a quick test of the Android
version reported to apps.

```sh
adb devices -l
adb shell getprop sys.boot_completed
adb shell getprop ro.build.type
adb shell getprop ro.product.model
NINJA_ARGS=--local_jobs=6 atest 'CtsOsTestCases:android.os.cts.BuildTest#testSdkInt'
```

## See changes on the virtual phone

Start the custom Cuttlefish build and open [the phone screen](https://localhost:8443/)
using the SSH port forward described above. Run the scripts below from the
product repo on the build VM. Make your edits in the AOSP checkout at `~/aosp`.

### Preview a UI edit as soon as you save

For example, to try a different Wi-Fi tile label in Quick Settings:

1. Start the watcher with `./scripts/preview-ui.py --target systemui --restart-systemui`.
2. Wait for **Watching**. In `~/aosp/frameworks/base/packages/SystemUI/res/values/strings.xml`,
   change the text in `quick_settings_wifi_label` and save.
3. Reopen Quick Settings on the phone after SystemUI restarts. The tile
   shows the new label.

Choose a watcher based on the part of the UI you're editing.

| Surface | Command | Source directory in `~/aosp` |
|---|---|---|
| Quick Settings, notifications, status bar, and lock screen | `./scripts/preview-ui.py --target systemui` | `frameworks/base/packages/SystemUI/res` |
| Home screen and app drawer | `./scripts/preview-ui.py --target launcher` | `packages/apps/Launcher3/res` or `packages/apps/Launcher3/quickstep/res` |
| Settings screens | `./scripts/preview-ui.py --target settings` | `packages/apps/Settings/res` |
| Resources shared by Android apps | `./scripts/preview-ui.py --target framework` | `frameworks/base/core/res/res` |

The watcher packages your edits as a temporary Android resource overlay.
It handles existing layout and drawable XML and values such as colors,
strings, dimensions, and styles, including variants like `values-night`.
Start the watcher before editing, with the same base APK in the build
output and on the phone. Add `--restart-systemui` for resources that SystemUI
caches. For a framework resource, reopen the app that uses it if needed.

Press Ctrl+C to remove the overlay and keep your source edits. If the
watcher was interrupted, run `./scripts/preview-ui.py --target TARGET clear`
with the same target. To preview another compatible package, run
`./scripts/preview-ui.py --help` for the package, resource directory, APK,
signing key, and overlayable group options.

### Build and deploy source changes

Stop the relevant watcher before deploying a build. Use the build workflow
for Java, Kotlin, or native code, new resource IDs, and changes you want
included in the APK or system image.

| What you changed or want to check | Command |
|---|---|
| An app such as SystemUI | `./scripts/iterate-aosp.sh SystemUI` |
| System services on the `system` partition | `./scripts/iterate-aosp.sh --sync system services` |
| You only need to check that a module compiles | `./scripts/iterate-aosp.sh --build-only libbinder` |
| You already built an APK and want to install it again | `./scripts/iterate-aosp.sh --deploy-only SystemUI` |
| The product definition or files that require new images | `./scripts/iterate-aosp.sh --image` |

The app command builds one module and installs its APK. The partition
command builds the requested modules, then uses AOSP's
[adevice](https://android.googlesource.com/platform/tools/asuite/+/refs/tags/android-15.0.0_r5/adevice/)
to sync changed files and choose the restart. From the AOSP lunch environment,
`adevice status --partitions system` shows what would change before a sync.
If it reports that an APK previously installed with adb would take
precedence over the bundled APK, use the app command to update that package
or test the bundled copy on a clean guest. The image command stops and
relaunches Cuttlefish and reuses the existing build output.

When you want a record of a tested build, save its exact source revisions
with `repo manifest -r -o "$HOME/aosp-custom-revisions.xml"` and its build
identifier with `adb shell getprop ro.build.fingerprint`. Commit local code
changes separately so the manifest can refer to them.

## How we maintain our Android source

We follow the source layout used by LineageOS. A manifest assembles the OS
from individual Git repositories. LineageOS's manifest fetches many projects
from AOSP and uses its own repositories for components such as Settings.
[LineageOS manifest](https://github.com/LineageOS/android/blob/lineage-24.0/default.xml)

- **Keep a pinned AOSP base.** [manifests/aosp-stock.xml](manifests/aosp-stock.xml)
  records the exact upstream revisions. [default.xml](default.xml) adds our
  product repo and selects our Settings revision.
- **Keep changes to existing components in their own repos.** Start with
  Settings at `~/aosp/packages/apps/Settings`. Our private Settings repo
  keeps the upstream Git history and our changes on `aosp-os/android17`.
  Fetch upstream updates from Google, build and test our merged changes,
  then update the Settings commit in the product manifest.
  [Our Settings repository](https://github.com/forma-works/aosp-settings)
- **Keep product configuration and new features modular.**
  [aosp_os_cf.mk](aosp_os_cf.mk) inherits the stock Cuttlefish phone and adds
  our product configuration. Put new features in their own Android build
  modules where practical. LineageOS likewise keeps shared product
  configuration and device support in separate source trees.
  [LineageOS product configuration](https://github.com/LineageOS/android_vendor_lineage) · [LineageOS device tree example](https://github.com/LineageOS/android_device_google_pantah)
- **Adopt upstream updates as tested sets.** Update the pinned AOSP base,
  merge the corresponding upstream changes into our modified repos, and
  resolve conflicts. Build, boot, and test the combined result before
  recording its manifest and build fingerprint.

Cuttlefish, the preview watcher, and `adevice` support our development
loop. A phone release would also need device support, release signing,
and a way to distribute updates. LineageOS maintains a separate Updater
app for that release workflow.
[LineageOS Updater](https://github.com/LineageOS/android_packages_apps_Updater)

## Review a change

Include a working case, a failing control and a reset or rollback check. Record the commands, relevant revisions and observed outputs. For new capabilities describe the host, permitted inputs, data lifetime and behavior after denial. Never promote a synthetic app test to a claim about a third-party app. Keep real conversations and credentials out of evidence.
