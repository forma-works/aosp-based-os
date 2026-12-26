#!/usr/bin/env bash
# Build all updates together so their temporary signature matches.
set -euo pipefail
: "${SDK:?Set SDK to aosp/prebuilts/sdk}"
dest=$(realpath "${1:?Supply an empty directory for the APKs}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
jar=$SDK/35/public/android.jar
tools=$SDK/tools/linux
aapt=$tools/bin/aapt2
mkdir -p "$dest" "$work/res/values" "$work/classes"
cp ids.xml "$work/res/values/"
"$aapt" compile --dir "$work/res" -o "$work/res.zip"
keytool -genkeypair -keystore "$work/test.p12" -alias test -keyalg RSA \
    -storepass disposable -dname CN=Courier -validity 2
versions=(1 2 3 4 5)
if [[ ${2:-} == --panels ]]; then versions=(6 7 8); fi
if [[ ${2:-} == --lag ]]; then versions=(9); fi
for version in "${versions[@]}"; do
    apk="$dest/$version.apk"
    "$aapt" link -I "$jar" --manifest AndroidManifest.xml --version-code "$version" \
        --java "$work" -o "$apk" "$work/res.zip"
    echo "package example.courier; class Build { static final int RELEASE = $version; }" > "$work/Build.java"
    javac --release 11 -classpath "$jar" -d "$work/classes" Courier.java "$work/Build.java" "$work/example/courier/R.java"
    java -cp "$tools/lib/d8.jar" com.android.tools.r8.D8 --min-api 28 --lib "$jar" \
        --output "$work" "$work/classes/example/courier/"*.class
    (cd "$work" && zip -q "$apk" classes.dex)
    java -jar "$tools/lib/apksigner.jar" sign --ks "$work/test.p12" --ks-pass pass:disposable "$apk"
done
