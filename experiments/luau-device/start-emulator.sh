#!/usr/bin/env bash
# Disposable GitHub-hosted runner only.
set -eo pipefail
image="system-images;android-35;google_apis;x86_64"
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
echo "$ANDROID_HOME/platform-tools" >> "$GITHUB_PATH"
sdkmanager "emulator" "$image" >/dev/null
export ANDROID_AVD_HOME="$RUNNER_TEMP/avd"
mkdir -p "$ANDROID_AVD_HOME"
echo no | avdmanager create avd --name reading --package "$image" --device pixel_6
if [ ! -f "$ANDROID_AVD_HOME/reading.ini" ]; then
  ini=$(find "$HOME" "$RUNNER_TEMP" -name reading.ini -print -quit)
  test -n "$ini" || { avdmanager list avd; exit 1; }
  export ANDROID_AVD_HOME=$(dirname "$ini")
fi
"$ANDROID_HOME/emulator/emulator" -list-avds | grep -Fx reading
sudo chown "$USER" /dev/kvm
adb start-server
"$ANDROID_HOME/emulator/emulator" -avd reading -port 5554 -no-window -no-audio \
  -no-snapshot -no-boot-anim -gpu swiftshader > "$RUNNER_TEMP/boot.log" 2>&1 &
pid=$!
trap 'tail -60 "$RUNNER_TEMP/boot.log"' ERR
for i in {1..120}; do
  kill -0 "$pid"
  if adb -s emulator-5554 shell getprop sys.boot_completed 2>/dev/null | grep -q 1; then
    adb -s emulator-5554 shell input keyevent 82
    exit 0
  fi
  sleep 2
done
tail -60 "$RUNNER_TEMP/boot.log"
exit 1
