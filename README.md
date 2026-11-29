# AOSP OS

This repository contains the custom Cuttlefish phone product, the pinned upstream
Android 17 build inputs, and workspace instructions. Google’s `repo` tool
fetches the AOSP source from Android Git repositories.

## Set up a fresh workspace

Set up an AOSP build host with Google's `repo` tool and Git access to this
private GitHub repository. In an empty directory on that host, run:

```sh
repo init -u https://github.com/marcellofuschi/aosp-os-product.git -b main
repo sync
device/aosp_os/cuttlefish/install-workspace-notes.sh "$PWD"
source build/envsetup.sh
lunch aosp_os_cf-aosp_current-userdebug
m
```

The notes installer copies `AGENTS.md` to the workspace root and `Project.txt`
to `~/project-notes/`. If either destination differs from the tracked copy,
merge the two copies before rerunning the script.

The upstream revisions come from the stock build's input snapshot and are pinned
by commit. The custom product follows `main`. To record exact revisions after
syncing, run `repo manifest -r -o aosp-custom-revisions.xml` from the workspace
root.
