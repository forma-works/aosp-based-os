#!/usr/bin/env bash
# Run only on the Linux lab host. Sign a disposable test APK.
set -euo pipefail
# Accept either the AOSP prebuilts or a standalone Android SDK.
if [[ -n ${SDK:-} ]]; then
    jar=$SDK/35/public/android.jar
    tools=$SDK/tools/linux
    aapt=$tools/bin/aapt2
else
    jar=${ANDROID_HOME:?Set ANDROID_HOME or SDK}/platforms/android-35/android.jar
    tools=$ANDROID_HOME/build-tools/35.0.0
    aapt=$tools/aapt2
fi
mkdir -p "$1"
out=$(realpath "$1")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
javac --release 11 -d "$work/check" Reading.java ReadingTest.java
java -ea -cp "$work/check" works.forma.reading.ReadingTest
javac --release 11 -classpath "$jar" -d "$work/classes" Board.java Reading.java
java -cp "$tools/lib/d8.jar" com.android.tools.r8.D8 --min-api 30 --lib "$jar" \
    --output "$work" "$work/classes/works/forma/reading/"*.class
"$aapt" link -I "$jar" --manifest AndroidManifest.xml --version-code 1 -o "$out/reading.apk"
(cd "$work" && zip -q "$out/reading.apk" classes.dex)
keytool -genkeypair -keystore "$work/test.p12" -alias lab -keyalg RSA \
    -storepass disposable -dname CN=Lab -validity 2
java -jar "$tools/lib/apksigner.jar" sign --ks "$work/test.p12" --ks-pass pass:disposable "$out/reading.apk"
