# AOSP OS

This repository contains the custom Cuttlefish phone product, pinned upstream
Android 17 revisions, host setup scripts, and project notes.

## Rebuild on a replacement VM

Use Ubuntu 24.04 with nested virtualization and access to this private GitHub
repository. The reference VM uses Google Cloud’s `n2-standard-16` machine type with
16 vCPUs, 62 GiB of RAM available to Linux,
and a 500 GiB Balanced persistent disk. See Project.txt for the current Google
Cloud project, zone, and VM settings. Configure SSH and GitHub authentication
separately.

Clone this repository outside the Android checkout. On the VM, install the build
dependencies and Cuttlefish host packages:

```sh
git clone https://github.com/marcellofuschi/aosp-os-product.git ~/aosp-os-product
~/aosp-os-product/scripts/aosp-setup.sh --host-only
~/aosp-os-product/scripts/aosp-tools.sh
```

Reconnect over SSH after the group changes. Install the two AppArmor profiles
and build the pinned workspace:

```sh
export PATH="$HOME/.local/bin:$PATH"
mkdir -p ~/aosp
cd ~/aosp
repo init --partial-clone --no-use-superproject -u https://github.com/marcellofuschi/aosp-os-product.git -b main
repo sync -c -j8
device/aosp_os/cuttlefish/install-workspace-notes.sh "$PWD"
device/aosp_os/cuttlefish/scripts/install-apparmor-profiles.sh "$PWD"
source build/envsetup.sh
lunch aosp_os_cf-aosp_current-userdebug
m
```

The notes installer copies the workspace instructions and project notes,
including the HTML concept file. Merge local edits if it reports a conflict.
The AppArmor installer renders the profiles for the actual checkout path and
loads them on the VM.

## Verify the custom image

From the build shell:

```sh
launch_cvd --daemon --num_instances=1 --report_anonymous_usage_stats=n
adb devices -l
adb shell getprop sys.boot_completed
adb shell getprop ro.build.type
adb shell getprop ro.product.model
adb shell getprop ro.build.fingerprint
NINJA_ARGS=--local_jobs=6 atest 'CtsOsTestCases:android.os.cts.BuildTest#testSdkInt'
repo manifest -r -o "$HOME/aosp-custom-revisions.xml"
```

Expect boot completion `1`, build type `userdebug`, and model
`AOSP OS Cuttlefish`. The six-job limit avoided the first smoke test running
out of memory on the reference VM.

The upstream revisions are pinned by commit in `manifests/aosp-stock.xml`. The
custom product follows `main`. Export the exact revisions after verification
to record the tested product commit.

The remaining scripts preserve the original VM workflow, which built the stock
product first and staged the custom product from a local mirror. The steps above
build the custom product directly using the pinned GitHub manifest.
