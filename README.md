# AOSP-based OS

This project is a way to learn how Android works by building it and changing
it. It uses the Android Open Source Project (AOSP) as its base and runs on
Cuttlefish, a virtual Android phone you can use in a browser. Today our build
uses the standard Cuttlefish phone setup and changes the model name to
**AOSP OS Cuttlefish**.

## What's in this repo

- [AndroidProducts.mk](AndroidProducts.mk) registers our Android build target.
  [aosp_os_cf.mk](aosp_os_cf.mk) defines what goes into that build.
- [default.xml](default.xml) and [manifests/aosp-stock.xml](manifests/aosp-stock.xml)
  tell Android's `repo` tool which Git projects to download. The Android 17
  projects are pinned to specific commits. Our project follows `main`.
- [scripts/](scripts/) contains host setup, build, and test scripts.
  [apparmor/](apparmor/) contains Ubuntu profiles used by the build tools and
  virtual phone.

The setup below creates two folders on the Linux machine. The first,
`~/aosp-based-os`, is a clone of this repo so you can run the setup scripts.
The second, `~/aosp`, is where you download and build Android. Inside it,
`repo sync` puts a copy of this repo at `device/aosp_os/cuttlefish` so the
Android build can find our makefiles. The two folders under `~` are example
locations. The path inside the Android workspace comes from the manifest.

## Build and run Android

### 1. Set up the Linux machine

Use an x86-64 Ubuntu 24.04 machine with sudo, GitHub access to this private
repo, and KVM, the Linux feature that runs the virtual phone. If Ubuntu itself
runs in a VM, enable nested virtualization. Our reference machine has 16 vCPUs,
about 62 GiB of RAM, and a 500 GiB disk.

```sh
git clone https://github.com/marcellofuschi/aosp-based-os.git ~/aosp-based-os
~/aosp-based-os/scripts/aosp-setup.sh --host-only
~/aosp-based-os/scripts/aosp-tools.sh --cuttlefish-only
```

The first script installs the Android build dependencies and the `repo` tool.
The second builds and installs Google's Cuttlefish host software from a pinned
revision. Log out and back in so your account gets access to KVM.

### 2. Download the Android source

Start in an empty directory for Android. These commands download the code
and load the Ubuntu AppArmor profiles needed by the build and virtual phone.

```sh
export PATH="$HOME/.local/bin:$PATH"
mkdir -p ~/aosp
cd ~/aosp
repo init --partial-clone --no-use-superproject -u https://github.com/marcellofuschi/aosp-based-os.git -b main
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

## Make your first change

Try changing `PRODUCT_MODEL` in `device/aosp_os/cuttlefish/aosp_os_cf.mk`
inside the Android workspace. Stop the phone with `stop_cvd`, run the same
build command, then launch the phone and check its model again. The build
reuses work it has already finished, including after an interruption.

When you want a record of a tested build, save its exact source revisions
with `repo manifest -r -o "$HOME/aosp-custom-revisions.xml"` and its build
identifier with `adb shell getprop ro.build.fingerprint`. Commit local code
changes separately so the manifest can refer to them.

## How the project will grow

The longer-term idea is a phone people can shape themselves. They could
change the home screen and theme, put actions from different apps on one
screen, or save a prompt for a task they repeat. Android would continue to
provide the foundation for ordinary Android apps and device features.
[Read the concept notes](malleable-smartphone-os-notes.html).

- Keep the build configuration, source manifests, and setup scripts here so
  someone can reproduce the whole system from this repo.
- Add our own code and tests here as we build it. Keep the screens and themes
  together. Put the code that gives those screens and prompts permission-checked
  access to Android and app features in its own module.
- If an experiment needs a lasting change to an Android component, keep that
  change in our own Git copy of the component and point the manifest at its
  tested commit. The manifest can still fetch the rest of Android from upstream.

[Project.txt](Project.txt) records the original VM setup and verification history.
