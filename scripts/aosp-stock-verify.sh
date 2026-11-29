#!/usr/bin/env bash
set -Ee -o pipefail
export PATH="$HOME/.local/bin:$PATH"
cd "$HOME/aosp"

while :; do
    pane_state=$(tmux list-panes -t aosp-stock:0 -F '#{pane_dead}:#{pane_dead_status}')
    case "$pane_state" in
        1:0) break ;;
        0:) sleep 15 ;;
        *)
            echo "Stock build exited with tmux pane state $pane_state. See ~/aosp-build.log."
            exit 1
            ;;
    esac
done

source build/envsetup.sh
lunch aosp_cf_x86_64_only_phone-aosp_current-userdebug

echo "=== Launching stock Cuttlefish $(date -Is) ==="
launch_cvd --daemon --num_instances=1 --report_anonymous_usage_stats=n
adb start-server
deadline=$((SECONDS + 600))
serial=
while (( SECONDS < deadline )); do
    mapfile -t devices < <(adb devices | awk '$2 == "device" {print $1}')
    if (( ${#devices[@]} == 1 )); then
        serial=${devices[0]}
        boot_completed=$(timeout 10s adb -s "$serial" shell getprop sys.boot_completed | tr -d '\r') || true
        if [[ "$boot_completed" == 1 ]]; then
            break
        fi
    fi
    sleep 5
done
adb devices -l
[[ -n "$serial" && "${boot_completed:-}" == 1 ]] || {
    echo 'Timed out waiting for exactly one booted adb device.'
    exit 1
}
build_type=$(adb -s "$serial" shell getprop ro.build.type | tr -d '\r')
fingerprint=$(adb -s "$serial" shell getprop ro.build.fingerprint | tr -d '\r')
[[ "$build_type" == userdebug && -n "$fingerprint" ]] || exit 1
printf 'Serial %s\nBoot complete %s\nBuild type %s\nFingerprint %s\n' "$serial" "$boot_completed" "$build_type" "$fingerprint"

repo manifest -r -o aosp-baseline.xml.new
cmp "$HOME/aosp-manifest.xml" aosp-baseline.xml.new
mv -f aosp-baseline.xml.new aosp-baseline.xml
echo 'Verified stock build revisions saved in aosp-baseline.xml.'

atest --serial "$serial" 'CtsOsTestCases:android.os.cts.BuildTest#testSdkInt'
echo "=== Stock verification passed $(date -Is) ==="
