#!/usr/bin/env bash
# Build the smallest requested target and deploy it to the custom Cuttlefish.
set -eo pipefail

usage() {
    cat <<'HELP'
Usage: iterate-aosp.sh MODULE
       iterate-aosp.sh --deploy-only MODULE
       iterate-aosp.sh --build-only MODULE [MODULE ...]
       iterate-aosp.sh --sync PARTITION[,PARTITION...] MODULE [MODULE ...]
       iterate-aosp.sh --image

A single APK installed under app/ or priv-app/ is updated with adb install -r.
Use --sync to build and use adevice on the named partitions, or --image for
changes that need new boot, partition, or product images.
AOSP_ROOT defaults to ~/aosp. Set ANDROID_SERIAL to select a guest.
HELP
}

mode=apk
case "${1:-}" in
    --help|-h) usage; exit 0 ;;
    --deploy-only) mode=deploy; shift ;;
    --build-only) mode=build; shift ;;
    --sync)
        mode=sync
        partitions="${2:?Pass a partition name or comma-separated list after --sync}"
        if [[ ! "$partitions" =~ ^[a-z][a-z0-9_]*(,[a-z][a-z0-9_]*)*$ ]]; then
            printf 'Invalid partition list: %s\n' "$partitions" >&2
            exit 2
        fi
        shift 2
        ;;
    --image) mode=image; shift ;;
esac
if [[ "$mode" == image && "$#" != 0 ]] ||
   [[ "$mode" != image && "$#" == 0 ]] ||
   [[ "$mode" =~ ^(apk|deploy)$ && "$#" != 1 ]]; then
    usage >&2
    exit 2
fi
for module in "$@"; do
    if [[ ! "$module" =~ ^[[:alnum:]_][[:alnum:]_.+-]*$ ]]; then
        printf 'Invalid module name: %s\n' "$module" >&2
        exit 2
    fi
done

cd "${AOSP_ROOT:-$HOME/aosp}"
iteration_cache="${XDG_CACHE_HOME:-$HOME/.cache}/aosp-iteration"
mkdir -p "$iteration_cache"
exec 9>"$iteration_cache/build-deploy.lock"
if ! flock -n 9; then
    printf 'An iterate-aosp build or deployment is already running.\n' >&2
    exit 1
fi

# Keep the normal AOSP configuration and its dependency tracking.
source build/envsetup.sh >/dev/null
if [[ "${ANDROID_BUILD_TOP:-}" != "$PWD" || "${TARGET_PRODUCT:-}" != aosp_os_cf ||
      "${TARGET_RELEASE:-}" != aosp_current || "${TARGET_BUILD_VARIANT:-}" != userdebug ||
      -z "${ANDROID_PRODUCT_OUT:-}" ]]; then
    lunch aosp_os_cf-aosp_current-userdebug >/dev/null
fi
export NINJA_ARGS="${NINJA_ARGS:---local_jobs=6}"

check_guest() {
    local properties
    properties="$(adb shell 'getprop ro.product.name; getprop ro.build.type; getprop sys.boot_completed')"
    if [[ "$properties" != $'aosp_os_cf\nuserdebug\n1' ]]; then
        printf 'Start the custom aosp_os_cf userdebug Cuttlefish before deploying.\n' >&2
        return 1
    fi
}

if [[ "$mode" == build ]]; then
    time m "$@"
    exit
fi

if [[ "$mode" == image ]]; then
    if [[ -n "${ANDROID_SERIAL:-}" ]]; then
        printf 'Unset ANDROID_SERIAL for a host-wide Cuttlefish image build.\n' >&2
        exit 2
    fi
    if cvd_status >/dev/null 2>&1; then
        stop_cvd
    fi
    time m
    launch_cvd --daemon --num_instances=1 --report_anonymous_usage_stats=n 9>&-
    timeout 180 bash -c '
        adb wait-for-device
        until [[ "$(adb shell getprop sys.boot_completed 2>/dev/null)" == 1 ]]; do sleep 1; done
    '
    check_guest
    exit
fi

ANDROID_SERIAL="$(adb get-serialno)"
export ANDROID_SERIAL
check_guest

if [[ "$mode" == sync ]]; then
    time m "$@"
    check_guest
    time adevice update --partitions "$partitions"
    exit
fi

if [[ "$mode" == apk ]]; then
    time m "$@" module-info
    check_guest
fi

apk="$(python3 - "$ANDROID_PRODUCT_OUT" "$1" <<'PY'
import json
from pathlib import Path
import sys

product = Path(sys.argv[1]).resolve()
module = sys.argv[2]
with (product / "module-info.json").open() as source:
    info = json.load(source).get(module, {})
paths = [
    path for item in info.get("installed", [])
    if (path := Path(item).resolve()).is_relative_to(product)
    and path.suffix == ".apk"
    and path.relative_to(product).parts[1:2] in {("app",), ("priv-app",)}
]
if "APPS" not in info.get("class", []) or len(paths) != 1:
    sys.exit(f"{module} does not have a single installed app APK. Use --sync, --image, or --build-only.")
print(paths[0])
PY
)"

package="$(aapt2 dump packagename "$apk")"
if [[ ! "$package" =~ ^[[:alnum:]_]+(\.[[:alnum:]_]+)+$ ]]; then
    printf 'Could not identify the app package in %s\n' "$apk" >&2
    exit 1
fi

time adb install --no-incremental -r "$apk"
for category in android.intent.category.LAUNCHER android.intent.category.HOME; do
    component="$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN \
        -c "$category" -p "$package" | tail -n 1)"
    if [[ "$component" == "$package/"* && "$component" =~ ^[[:alnum:]_./\$]+$ ]]; then
        adb shell 'input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard'
        if ! launch_result="$(timeout 20 adb shell am start -W -a android.intent.action.MAIN \
            -c "$category" -n "$component")" || [[ "$launch_result" != *"Status: ok"* ]]; then
            printf 'APK installed. Could not open %s on the guest.\n%s\n' \
                "$component" "$launch_result" >&2
            exit 1
        fi
        printf '%s\n' "$launch_result"
        break
    fi
done
