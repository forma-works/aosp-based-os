#!/usr/bin/env bash
# Disposable x86_64 Cuttlefish guest only. Uses AOSP prebuilts and JDK 21.
set -euo pipefail
: "${SDK:?Set SDK to the AOSP prebuilts/sdk directory}"
: "${ANDROID_SERIAL:?Select the test guest}"
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
jar=$SDK/35/public/android.jar
tools=$SDK/tools/linux
javac --release 11 -classpath "$jar" -d "$out" Board.java
java -cp "$tools/lib/d8.jar" com.android.tools.r8.D8 --min-api 28 --lib "$jar" \
    --output "$out" "$out/works/forma/fixture/Board.class"
"$tools/bin/aapt2" link -I "$jar" --manifest AndroidManifest.xml -o "$out/base.apk"
(cd "$out" && zip -q base.apk classes.dex)
keytool -genkeypair -keystore "$out/test.p12" -alias fixture -keyalg RSA \
    -storepass disposable -dname CN=Fixture -validity 2
java -jar "$tools/lib/apksigner.jar" sign --ks "$out/test.p12" --ks-pass pass:disposable "$out/base.apk"
adb install "$out/base.apk"
