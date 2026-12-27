#!/usr/bin/env bash
# Disposable GitHub-hosted runner only.
set -eo pipefail
image="system-images;android-${1:-35};google_apis;x86_64"
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
echo "$ANDROID_HOME/platform-tools" >> "$GITHUB_PATH"
# Older runner images can write target=android-0 for API 37.0. That guest
# can reach boot_completed while SurfaceFlinger crashes in RegionSampling.
# See https://github.com/actions/runner-images/issues/14484
if [[ "${1:-35}" == "37.0" ]]; then
  sdkmanager "cmdline-tools;22.0" >/dev/null
  export PATH="$ANDROID_HOME/cmdline-tools/22.0/bin:$PATH"
  test -x "$ANDROID_HOME/cmdline-tools/22.0/bin/avdmanager"
fi
sdkmanager --version
sdkmanager "emulator" "$image" >/dev/null
export ANDROID_AVD_HOME="$RUNNER_TEMP/avd"
mkdir -p "$ANDROID_AVD_HOME"
echo no | avdmanager create avd --name forma_lab --package "$image" --device pixel_6
if [ ! -f "$ANDROID_AVD_HOME/forma_lab.ini" ]; then
  ini=$(find "$HOME" "$RUNNER_TEMP" -name forma_lab.ini -print -quit)
  test -n "$ini" || { avdmanager list avd; exit 1; }
  export ANDROID_AVD_HOME=$(dirname "$ini")
fi
target=$(sed -n 's/^target=//p' "$ANDROID_AVD_HOME/forma_lab.ini")
echo "AVD target: $target"
[[ "$target" == "android-${1:-35}" ]] || { echo "Unexpected Android target"; exit 1; }
"$ANDROID_HOME/emulator/emulator" -list-avds | grep -Fx forma_lab
sudo chown "$USER" /dev/kvm
# First boot of a Google APIs image also provisions Play services. Reserve
# space for that work, the fixture runner, screenshots and a screen recording.
df -h "$RUNNER_TEMP"
config="$ANDROID_AVD_HOME/forma_lab.avd/config.ini"
sed -i '/^disk.dataPartition.size[[:space:]]*=/d' "$config"
echo 'disk.dataPartition.size=4G' >> "$config"
adb start-server
"$ANDROID_HOME/emulator/emulator" -avd forma_lab -port 5554 -no-window -no-audio \
  -memory 3072 -partition-size 4096 -no-snapshot -no-boot-anim -gpu swiftshader > "$RUNNER_TEMP/boot.log" 2>&1 &
pid=$!
trap 'tail -60 "$RUNNER_TEMP/boot.log"' ERR
for i in {1..120}; do
  kill -0 "$pid"
  if adb -s emulator-5554 shell getprop sys.boot_completed 2>/dev/null | grep -q 1; then
    phone=(adb -s emulator-5554 shell)
    "${phone[@]}" settings put system screen_off_timeout 1800000
    "${phone[@]}" svc power stayon true
    "${phone[@]}" input keyevent KEYCODE_WAKEUP
    "${phone[@]}" wm dismiss-keyguard
    "${phone[@]}" df -h /data
    # sys.boot_completed can precede SDK setup handing HOME to the stock
    # launcher. Require a responsive, focused launcher before changing roles.
    stable=""
    deadline=$((SECONDS+150))
    while (( SECONDS < deadline )); do
      # Services may restart during first boot. Do not retain a stale XML
      # dump across restarts, or assign Home until the framework settles.
      holder=$("${phone[@]}" cmd role get-role-holders --user 0 android.app.role.HOME || true)
      server=$("${phone[@]}" pidof system_server || true)
      display=$("${phone[@]}" pidof surfaceflinger || true)
      if [[ -z "$server" || -z "$display" || "$server:$display:$holder" != "$stable" ]]; then
        stable="$server:$display:$holder"
        echo "Waiting for stable Android services ($stable)"
        sleep 5
        continue
      fi
      case "$holder" in
        com.google.android.apps.nexuslauncher|com.android.launcher3)
          if "${phone[@]}" dumpsys window | grep 'mCurrentFocus=' | grep -F "$holder/" &&
             "${phone[@]}" rm -f /data/local/tmp/boot.xml &&
             "${phone[@]}" uiautomator dump /data/local/tmp/boot.xml &&
             "${phone[@]}" cat /data/local/tmp/boot.xml | grep -F "package=\"$holder\"" >/dev/null &&
             [[ "$display" == "$("${phone[@]}" pidof surfaceflinger)" ]]; then
            "${phone[@]}" rm -f /data/local/tmp/boot.xml
            echo "Ready: $holder"
            exit 0
          fi ;;
      esac
      sleep 2
    done
    echo "Stock launcher not ready: $holder"
    "${phone[@]}" dumpsys window | grep 'mCurrentFocus=' || true
    "${phone[@]}" logcat -b crash -d -t 40 || true
    "${phone[@]}" df -h /data || true
    exit 1
  fi
  sleep 2
done
tail -60 "$RUNNER_TEMP/boot.log"
exit 1
