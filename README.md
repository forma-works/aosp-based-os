# AOSP-based OS

A custom Android OS project built on AOSP for Cuttlefish. The current goal is
to learn how Android is built and experiment with changes in a virtual phone.
The custom product inherits the stock x86-64 Cuttlefish phone configuration and
displays **AOSP OS Cuttlefish** as its model.

## How the checkout fits together

This repo contains the custom product makefiles, source manifests,
[build and setup scripts](scripts/), and [Ubuntu AppArmor profiles](apparmor/).

There are two checkouts on your Linux build machine.

- **Setup checkout.** Clone this Git repository anywhere convenient so you
  can run the host setup scripts. They install Ubuntu build dependencies and
  build and install Cuttlefish host packages from a pinned revision of Google's
  `android-cuttlefish` repository. Cuttlefish uses KVM to run the Android image.
- **Android workspace.** Pick a separate directory for the full source tree.
  In that directory, `repo init` selects this repository's manifest and
  `repo sync` fetches the pinned Android 17 source and the custom product.
  The manifest places the product at `device/aosp_os/cuttlefish` relative to
  the workspace root. Edit the makefiles there when testing product changes.

The commands below use `~/aosp-based-os` for the setup checkout and
`~/aosp` for the Android workspace. You can choose either location.

| File | What it controls |
| --- | --- |
| [default.xml](default.xml) | Adds the custom product from this repository's `main` branch. |
| [manifests/aosp-stock.xml](manifests/aosp-stock.xml) | Pins the upstream Android 17 repositories to specific commits. |
| [AndroidProducts.mk](AndroidProducts.mk) | Registers the custom product and its lunch target. |
| [aosp_os_cf.mk](aosp_os_cf.mk) | Inherits the stock phone configuration and sets the custom product name and model. |

## Set up a build host

Use an x86-64 Ubuntu 24.04 machine with KVM access, sudo, and Git credentials
that can read this private repository. Enable nested virtualization if the host
is itself a VM. For sizing, the reference build host has 16 vCPUs, about 62 GiB
of RAM available to Linux, and a 500 GiB disk.

Clone the project outside the Android source tree and install the host
dependencies and Cuttlefish packages.

```sh
git clone https://github.com/marcellofuschi/aosp-based-os.git ~/aosp-based-os
~/aosp-based-os/scripts/aosp-setup.sh --host-only
~/aosp-based-os/scripts/aosp-tools.sh --cuttlefish-only
```

Reconnect over SSH so the new Linux group memberships take effect. On a fresh
host, sync into an empty directory and load the AppArmor profiles for the
checkout's build sandbox and virtual machine.

```sh
export PATH="$HOME/.local/bin:$PATH"
mkdir -p ~/aosp
cd ~/aosp
repo init --partial-clone --no-use-superproject -u https://github.com/marcellofuschi/aosp-based-os.git -b main
repo sync -c -j8
device/aosp_os/cuttlefish/scripts/install-apparmor-profiles.sh "$PWD"
```

## Build and boot

From the Android checkout, select the custom target and build it. If a
Cuttlefish instance is already using this checkout's images, run `stop_cvd`
from the build shell before rebuilding.

```sh
cd ~/aosp
source build/envsetup.sh
lunch aosp_os_cf-aosp_current-userdebug
NINJA_ARGS=--local_jobs=6 m
launch_cvd --daemon --num_instances=1 --report_anonymous_usage_stats=n
```

Run the same build command after editing the product makefile. It reuses
previous build outputs, including after an interruption. The six-job limit
keeps parallel build and test work within the reference VM's memory.

## Verify the running image

With one device connected, wait until `sys.boot_completed` returns `1`.
Confirm the build type is `userdebug` and the model is `AOSP OS Cuttlefish`,
then run the SDK-level smoke test.

```sh
adb devices -l
adb shell getprop sys.boot_completed
adb shell getprop ro.build.type
adb shell getprop ro.product.model
adb shell getprop ro.build.fingerprint
NINJA_ARGS=--local_jobs=6 atest 'CtsOsTestCases:android.os.cts.BuildTest#testSdkInt'
```

To record the exact revisions tested, export a manifest from the Android
checkout. Save it with the build fingerprint and test result. Commit or back
up any local source changes separately.

```sh
repo manifest -r -o "$HOME/aosp-custom-revisions.xml"
```

[Project.txt](Project.txt) has the original VM recovery steps and stock
verification history. The [concept notes](malleable-smartphone-os-notes.html)
describe the longer-term direction.
