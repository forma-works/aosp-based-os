#!/usr/bin/env bash
# Build the independent app and an instrumented observer that targets itself.
set -euo pipefail
: "${SDK:?Set SDK to aosp/prebuilts/sdk}"
mkdir -p "$1"
dest=$(realpath "$1")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
jar=$SDK/35/public/android.jar
tools=$SDK/tools/linux
for name in Twins Reader; do
    folder=$work/$name
    mkdir -p "$folder/classes"
    apk=$dest/$name.apk
    "$tools/bin/aapt2" link -I "$jar" --manifest "$name.xml" --version-code 1 -o "$apk"
    javac --release 11 -classpath "$jar" -d "$folder/classes" "$name.java"
    java -cp "$tools/lib/d8.jar" com.android.tools.r8.D8 --min-api 30 --lib "$jar" \
        --output "$folder" "$folder/classes/example/"*/*.class
    (cd "$folder" && zip -q "$apk" classes.dex)
    keytool -genkeypair -keystore "$folder/key.p12" -alias lab -keyalg RSA \
        -storepass disposable -dname CN=Lab -validity 2
    java -jar "$tools/lib/apksigner.jar" sign --ks "$folder/key.p12" --ks-pass pass:disposable "$apk"
done
