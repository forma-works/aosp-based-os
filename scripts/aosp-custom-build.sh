#!/usr/bin/env bash
set -Ee -o pipefail
export PATH="$HOME/.local/bin:$PATH"
cd "$HOME/aosp"

while tmux has-session -t =aosp-stock-verify 2>/dev/null; do
    sleep 15
done
[[ -s aosp-baseline.xml ]]
grep -q 'Stock verification passed' "$HOME/aosp-stock-verify.log"

source build/envsetup.sh
lunch aosp_cf_x86_64_only_phone-aosp_current-userdebug
stop_cvd

mkdir -p .repo/local_manifests
python3 - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET

product_remote = ET.Element("remote", {
    "name": "aosp-os",
    "fetch": (Path.home() / "aosp-repos").as_uri(),
})
product = ET.Element("project", {
    "name": "aosp-os-product",
    "path": "device/aosp_os/cuttlefish",
    "remote": "aosp-os",
    "revision": "refs/heads/main",
})
overlay = ET.Element("manifest")
overlay.extend([product_remote, product])
ET.indent(overlay, space="  ")
with Path(".repo/local_manifests/aosp-product.xml").open("xb") as output:
    ET.ElementTree(overlay).write(output, encoding="utf-8", xml_declaration=True)

dev_manifest = ET.parse("aosp-baseline.xml")
root = dev_manifest.getroot()
root.find("remote[@name='aosp']").set("fetch", "https://android.googlesource.com")
root.insert(1, product_remote)
root.append(product)
ET.indent(root, space="  ")
with (Path.home() / "aosp-development.xml").open("xb") as output:
    dev_manifest.write(output, encoding="utf-8", xml_declaration=True)
PY
repo sync -c -j2 --no-manifest-update device/aosp_os/cuttlefish
git -C device/aosp_os/cuttlefish log -1 --oneline
lunch aosp_os_cf-aosp_current-userdebug
m

echo "=== Launching custom Cuttlefish $(date -Is) ==="
launch_cvd --daemon --num_instances=1 --resume=false --report_anonymous_usage_stats=n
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
product_model=$(adb -s "$serial" shell getprop ro.product.model | tr -d '\r')
fingerprint=$(adb -s "$serial" shell getprop ro.build.fingerprint | tr -d '\r')
printf 'Serial %s\nBoot complete %s\nBuild type %s\nProduct model %s\nFingerprint %s\n' "$serial" "$boot_completed" "$build_type" "$product_model" "$fingerprint"
[[ "$build_type" == userdebug && "$product_model" == 'AOSP OS Cuttlefish' && -n "$fingerprint" ]]
repo manifest -r -o "$HOME/aosp-custom-revisions.xml"
atest --serial "$serial" 'CtsOsTestCases:android.os.cts.BuildTest#testSdkInt'
echo "=== Custom verification passed $(date -Is) ==="
