#!/usr/bin/env bash
# Build the standalone test assistant. Keep the output directory private and outside git.
set -euo pipefail
umask 077
mkdir -p "${1:?Pass a disposable output directory}"
out=$(cd "$1" && pwd)
cd "$(dirname "$0")"
if [[ -n ${SDK:-} ]]; then
    jar=$SDK/35/public/android.jar
    tools=$SDK/tools/linux
    aapt=$tools/bin/aapt2
else
    jar=${ANDROID_HOME:?Set ANDROID_HOME or SDK}/platforms/android-35/android.jar
    tools=$ANDROID_HOME/build-tools/35.0.0
    aapt=$tools/aapt2
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
"$aapt" compile --dir res -o "$work/res.zip"
"$aapt" link -I "$jar" --manifest AndroidManifest.xml --version-code 1 \
    --java "$work/generated" -o "$work/ask.apk" "$work/res.zip"
javac --release 11 -encoding UTF-8 -classpath "$jar" -d "$work/classes" \
    "$work/generated/works/forma/ask/R.java" Ask.java AskTile.java Mailbox.java
java -cp "$tools/lib/d8.jar" com.android.tools.r8.D8 --min-api 34 --lib "$jar" \
    --output "$work" "$work"/classes/works/forma/ask/*.class
(cd "$work" && zip -q ask.apk classes.dex)
# Reuse the throwaway test key for updates in the same disposable lab.
if [[ ! -e "$out/lab.p12" ]]; then
    keytool -genkeypair -keystore "$out/lab.p12" -alias lab -keyalg RSA \
        -storepass disposable -dname CN=Lab -validity 30
fi
java -jar "$tools/lib/apksigner.jar" sign --ks "$out/lab.p12" --ks-pass pass:disposable \
    --out "$out/ask.apk" "$work/ask.apk"
