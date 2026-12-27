---
layout: guide
title: Work on AOSP
permalink: /platform/
nav_order: 20
nav_title: Work on AOSP
---

# Work on AOSP

Build the virtual phone when you need to change platform resources, native modules or the product image. Follow the [build instructions](https://github.com/forma-works/aosp-based-os#build-and-run-android) for host setup, checkout, build and first boot. The standalone Luau probes can run on a stock development guest.

## Find the source that actually builds

The checkout used to install the tools and the product project inside the Android tree are separate Git worktrees. Make product edits in `device/aosp_os/cuttlefish` inside the Android tree. Check your paths before starting.

~~~sh
cd ~/aosp
source build/envsetup.sh
lunch aosp_os_cf-aosp_current-userdebug
repo status
adb devices -l
adb shell getprop ro.product.model
~~~

Select a single test guest. The custom product reports `AOSP OS Cuttlefish`. If a stock image is running, verify the launch environment and product selection before diagnosing a missing product change.

## Choose a deployment path

Run the following from the Android root in the lunch shell.

~~~sh
product=device/aosp_os/cuttlefish
"$product/scripts/preview-ui.py" --target systemui --restart-systemui
~~~

Wait for **Watching**. Edit `quick_settings_wifi_label` in `frameworks/base/packages/SystemUI/res/values/strings.xml`. Reopen Quick Settings. Check both the edited label and an adjacent tile. Stop with Ctrl+C and confirm the overlay disappears. The file edit remains. If interrupted, use `"$product/scripts/preview-ui.py" --target systemui clear`.

| Change | Command from the product directory |
| --- | --- |
| Existing Settings resource | `./scripts/preview-ui.py --target settings` |
| Java or Kotlin in SystemUI, new resource IDs | `./scripts/iterate-aosp.sh SystemUI` |
| Compile only | `./scripts/iterate-aosp.sh --build-only libbinder` |
| Services on the system partition | `./scripts/iterate-aosp.sh --sync system services` |
| Product definition | `./scripts/iterate-aosp.sh --image` |

Stop the watcher before deploying. A resource overlay cannot add behavior. A package installed through ADB can mask a bundled copy. Inspect `adevice status --partitions system` before syncing. The image path restarts Cuttlefish.

## Submit a platform change

Keep modifications to Settings in `packages/apps/Settings`. Build and test that revision before changing its pin in `default.xml`. Keep product changes in `aosp_os_cf.mk` and new functionality in separate modules where practical. Run a focused `atest` for the behavior. Boot the combined image and inspect the same surface after restart.

From the Android root, capture `repo manifest -r -o "$HOME/aosp-custom-revisions.xml"` and `adb shell getprop ro.build.fingerprint`. Record uncommitted edits separately. A manifest records revisions and cannot recover a dirty worktree.
