---
layout: guide
title: Forma OS Workspace Brief
permalink: /project.html
nav_order: 20
nav_title: Workspace brief
---

# Forma OS workspace brief

Project context for Codex CLI and VS Code. When setting up a new machine, use the [current build guide](https://github.com/forma-works/aosp-based-os#build-and-run-android). The VM setup and build checkpoints below are historical.

**January 2, 2027.** Start assistant work on the [Mac](../ask/#develop-on-a-mac-without-a-phone). It can run the local model, replay conversations, build all three lab APKs and test Java behavior. Use the [Android 17 emulator workflow](https://github.com/forma-works/aosp-based-os/actions/workflows/ask.yml) for app switching and screen checks. Reserve the AOSP host for platform builds and Cuttlefish-specific integration. This changes where we test. The [agent plan](../agent-plan/) still targets Android 17.

## Goal

I am building a custom Android OS on top of AOSP from a MacBook Pro. I use Codex CLI over SSH and VS Code Remote SSH from the MacBook Pro to work in the Linux checkout. The Ubuntu VM builds the userdebug image, runs one Cuttlefish instance, and handles device verification with adb and atest.

My immediate goal is to learn AOSP by experimenting with it. I am new to AOSP and want to get familiar with the source tree, build workflow, and how changes behave on Cuttlefish. Let the experiments inform what I build next.

The [concept notes](concept-notes.html) describe the longer-term direction. Use it as background only. Choose experiments based on what I want to learn and wait for an explicit request before turning a concept from that file into implementation work.

Keep build notes, decisions, and copies of manifests alongside this brief. My source checkout and build outputs live on the Linux VM. AOSP uses Google's repo tool to manage its upstream Git projects.

## Environment

- **Google Cloud project** — aosp-cuttlefish-516119
- **VM** — aosp-dev
- **Zone** — europe-west1-b
- **Local workstation** — MacBook Pro running macOS on Apple silicon (arm64)
- **Build and test host** — Ubuntu VM with nested virtualization and a 500 GiB Balanced persistent disk
- **SSH alias on macOS** — aosp-dev
- **Remote checkout** — /home/marcellofuschi1/aosp
- **AOSP release** — android17-release, selected through android-latest-release
- **Manifest revision** — ad156f32caaa06dae91c02d443f6a8fe210eaa54
- **Stock lunch target** — aosp_cf_x86_64_only_phone-aosp_current-userdebug
- **Custom lunch target** — aosp_os_cf-aosp_current-userdebug
- **Custom model** — AOSP OS Cuttlefish

The VM has a six-hour automatic stop. Stopping it ends running builds and Cuttlefish sessions. The disk retains source and completed outputs and continues to incur storage charges. Check the VM's status before assuming it is running. After a restart, update the HostName for aosp-dev in ~/.ssh/config if the external IP changed. The Mac has Google Cloud CLI credentials and a Compute Engine SSH key configured.

## Last verified state — 29 november 2026, 10:51 cet

- The VM was running and SSH from the Mac worked. Codex CLI was installed inside the VM.
- Cuttlefish host packages cuttlefish-base and cuttlefish-user 1.60.0 were installed, and the Linux user could write to /dev/kvm.
- The original repo sync failed during checkout. A retry completed successfully against the same manifest revision and saved the build input snapshot at ~/aosp-manifest.xml.
- The stock build was compiling at about 15%. The pre-build snapshot records inputs. The verified baseline is created only after the stock image boots and the revisions match that snapshot.
- The aosp-stock-verify job is queued to boot one stock instance, check adb, export ~/aosp/aosp-baseline.xml, and run the Atest smoke test. The Android boot and Atest results are pending at this checkpoint.
- The branded product is already staged in a Git mirror on the VM at ~/aosp-repos/aosp-os-product.git. The aosp-custom job waits for stock verification, then adds the product via a local AOSP manifest at device/aosp_os/cuttlefish, builds it, and checks the model property. Reuse the staged product and queued work if present.

## Build checkpoint — 29 november 2026, 11:00 utc (12:00 cet)

- aosp-stock was running at 44% with 86,986 of 194,417 build tasks complete (~/aosp-build.log).
- aosp-stock-verify was waiting for the stock build. Android boot and the Atest smoke test were still pending, and ~/aosp-stock-verify.log was empty.
- aosp-custom was waiting for stock verification. The build had not started, and ~/aosp-custom-build.log was empty.
- All three tmux sessions were left running.

## Build checkpoint — 29 november 2026, 20:55 utc

- The stock build completed and Android booted as userdebug. The verified pinned stock manifest is at ~/aosp/aosp-baseline.xml.
- Ubuntu 24.04 AppArmor blocked user namespace operations in both the prebuilt nsjail and the Cuttlefish crosvm. The VM loads per-executable profiles from /etc/apparmor.d/aosp-nsjail and /etc/apparmor.d/aosp-crosvm. Recreate both profiles with the actual executable paths when provisioning another VM.
- The first Atest attempt exhausted the VM's memory while running R8 jobs. The verification retry and queued custom job use NINJA_ARGS=--local_jobs=6 on this VM. Check the live logs for the test and custom build results.

## How to resume

Run these commands in macOS Terminal. If the VM is stopped and you are ready to resume work, start it from the MacBook Pro before connecting.

```sh
gcloud compute instances describe aosp-dev \
  --project=aosp-cuttlefish-516119 --zone=europe-west1-b \
  --format='value(status)'
```

```sh
# Run only if the VM is stopped.
gcloud compute instances start aosp-dev \
  --project=aosp-cuttlefish-516119 --zone=europe-west1-b
```

```sh
ssh aosp-dev
```

On the VM, check the detached jobs and their logs before restarting anything.

```sh
tmux ls
tmux list-panes -t aosp-stock:0 -F '#{pane_dead}:#{pane_dead_status}'
tail -n 15 ~/aosp-setup.log
tail -n 15 ~/aosp-tools.log
tail -n 15 ~/aosp-build.log
tail -n 15 ~/aosp-stock-verify.log
tail -n 15 ~/aosp-custom-build.log
```

The stock tmux pane is retained after exit. A pane state of 0: means it is running, and 1:0 means it exited successfully. If the VM stopped during a build, check the logs and resume the incomplete step using the existing checkout and output directory. After the first successful build, restarting the VM and launching Cuttlefish can reuse the saved image.

## Resume an interrupted custom build

Once the local manifest exists and the custom product has synced, resume the
build directly from the existing output directory. The original pipeline
creates manifest files as part of its first run.

```sh
cd ~/aosp
source build/envsetup.sh
lunch aosp_os_cf-aosp_current-userdebug
NINJA_ARGS=--local_jobs=6 m
```

After a successful build, launch Cuttlefish and verify the running model and
Android SDK using the development loop below. Use NINJA_ARGS=--local_jobs=6
with Atest if its dependencies need to be rebuilt. The stock build, stock
boot, revision comparison, and testSdkInt all passed on 29 November 2026.

## Open the source with codex cli and vs code

Codex CLI sign-in on aosp-dev was completed and verified on 29 November 2026.

From macOS Terminal, check whether Codex CLI is already signed in on the VM.

```sh
ssh aosp-dev 'codex login status'
```

If it is signed out, run the device sign-in from the Mac and complete it in your browser. Codex reuses the saved sign-in across SSH sessions and normal VM restarts.

```sh
ssh -t aosp-dev 'codex login --device-auth'
```

To work with Codex from macOS Terminal, connect to the VM and start Codex from the checkout.

```sh
ssh aosp-dev
cd ~/aosp
codex --yolo
```

My preference for Codex CLI sessions on aosp-dev is to use --yolo. This bypasses Codex approval prompts and sandboxing on the VM.

In VS Code on the Mac, install the Microsoft Remote - SSH extension. Run Remote-SSH: Connect to Host from the Command Palette, select aosp-dev, and open /home/marcellofuschi1/aosp. You can also run codex --yolo from the integrated terminal in that remote VS Code window.

## Development loop

Start with product-level configuration for branding. Changes to an existing framework implementation belong under frameworks/base. Keep a patch or source snapshot of any custom edits you want to recover.

After connecting from the MacBook Pro, run the following in the VM's SSH shell or VS Code's remote integrated terminal. The x86_64 lunch target refers to the Cuttlefish guest. The MacBook Pro's arm64 architecture does not change that target. If Cuttlefish is already running, run stop_cvd before rebuilding images in the same output directory. Use the stock target during baseline verification and the custom target once it is integrated.

```sh
cd ~/aosp
source build/envsetup.sh
lunch aosp_os_cf-aosp_current-userdebug
m
launch_cvd --daemon --num_instances=1
```

Once adb sees one device, wait for sys.boot_completed to return 1 and confirm the build type is userdebug. The custom build should report AOSP OS Cuttlefish as its product model. Use the test that covers the change. This is the initial smoke test.

```sh
adb devices -l
adb shell getprop sys.boot_completed
adb shell getprop ro.build.type
adb shell getprop ro.product.model
adb shell getprop ro.build.fingerprint
atest 'CtsOsTestCases:android.os.cts.BuildTest#testSdkInt'
```

## What to save with this project brief

- Copy aosp-baseline.xml from the VM once the stock build boots and the revision check passes. The export command from ~/aosp is repo manifest -r -o aosp-baseline.xml.
- For custom builds worth keeping, save the lunch target, fingerprint, test results, and exact manifest. The queued pipeline generates ~/aosp-development.xml for the pinned upstream baseline plus the product branch and ~/aosp-custom-revisions.xml for the exact custom build revisions.
- Back up the custom source or a patch if it lives only on the VM. A manifest records commit IDs. Uncommitted edits and source stored only on a lost VM disk require their own backup.
- Update this brief or add a dated note after each milestone. Treat the checkpoint above as historical and consult live VM state and logs for progress.
