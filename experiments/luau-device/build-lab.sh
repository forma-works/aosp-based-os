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
lab=$2
cd "$(dirname "$0")/$lab"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
case "$lab" in
    reading)
        javac --release 11 -d "$work/check" Reading.java ReadingTest.java
        java -ea -cp "$work/check" works.forma.reading.ReadingTest
        sources=(Board.java Reading.java)
        ;;
    home)
        javac --release 11 -d "$work/check" Layout.java Journal.java Ledger.java JournalTest.java LedgerTest.java
        java -ea -cp "$work/check" works.forma.home.JournalTest
        java -ea -cp "$work/check" works.forma.home.LedgerTest
        sources=(Apps.java Home.java Session.java Layout.java Journal.java Ledger.java ExpenseView.java)
        ;;
    *) echo "Unknown lab" >&2; exit 2 ;;
esac
javac --release 11 -classpath "$jar" -d "$work/classes" "${sources[@]}"
java -cp "$tools/lib/d8.jar" com.android.tools.r8.D8 --min-api 30 --lib "$jar" \
    --output "$work" "$work/classes/works/forma/$lab/"*.class
"$aapt" link -I "$jar" --manifest AndroidManifest.xml --version-code 1 -o "$out/$lab.apk"
(cd "$work" && zip -q "$out/$lab.apk" classes.dex)
keytool -genkeypair -keystore "$work/test.p12" -alias lab -keyalg RSA \
    -storepass disposable -dname CN=Lab -validity 2
java -jar "$tools/lib/apksigner.jar" sign --ks "$work/test.p12" --ks-pass pass:disposable "$out/$lab.apk"
