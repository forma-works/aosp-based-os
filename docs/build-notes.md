---
layout: guide
title: Build notes and verification history
nav_order: 60
nav_title: Build notes
---

# Build notes and verification history

Forma’s Android prototype builds on a pinned AOSP release. Cuttlefish lets developers boot the build as a virtual phone and verify changes before testing on hardware.

## Set up and build

Follow the [current build guide](https://github.com/forma-works/aosp-based-os#build-and-run-android) for host setup, pinned source sync, build commands, and phone verification. The Forma Settings fork requires GitHub access. The product manifest selects the fork revision and the pinned upstream Android source.

## First Cuttlefish builds

These checkpoints are from November 29, 2026.

- **Source sync.** The initial checkout failed. A retry completed against the same pinned manifest. Recording the manifest before and after the build made it possible to verify the inputs.
- **Stock baseline.** The stock image finished building and booted as `userdebug`. The stock lunch target was `aosp_cf_x86_64_only_phone-aosp_current-userdebug`.
- **Forma target.** The custom product uses `aosp_os_cf-aosp_current-userdebug`. One milestone was to check that the phone reports `AOSP OS Cuttlefish` after boot.
- **Host permissions.** Ubuntu AppArmor blocked user namespaces for `nsjail` and `crosvm`. The host setup includes profiles for those tools.
- **Test memory.** The first Atest run exhausted memory during R8 work. The retry lowered Ninja’s local parallelism to six jobs. This checkpoint does not record a passing test result.

When recording a new build, save the resolved manifest, build fingerprint, boot result, and test results. Treat dated checkpoints as historical and check live logs before resuming a build.
