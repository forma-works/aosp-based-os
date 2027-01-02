#!/bin/bash
# Compile and verify the lab APKs on Apple silicon without a system SDK or JDK.
set -euo pipefail
umask 077
if [[ $# -gt 1 || ( $# -eq 1 && ${1:-} != --all && ${1:-} != --replay ) ]]; then
    echo "Usage: bash mac-check.sh [--all | --replay]" >&2
    exit 2
fi
if [[ $(uname -sm) != "Darwin arm64" ]]; then
    echo "This build check requires an Apple silicon Mac." >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
cache=${FORMA_CACHE:-"$root/.forma-cache"}/native
mkdir -p "$cache"
cache=$(cd "$cache" && pwd)
work=$(mktemp -d "$cache/.check.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT

matches() {
    local digest
    digest=$(shasum -a 256 < "$1") || return 1
    [[ ${digest%% *} == "$2" ]]
}

fetch() {
    local url=$1 file=$2 hash=$3
    if [[ -f "$file" ]] && matches "$file" "$hash"; then return; fi
    echo "Downloading ${file##*/}…" >&2
    mkdir -p "$(dirname "$file")"
    curl --proto '=https' --proto-redir '=https' --fail --location --silent --show-error \
        --retry 2 --connect-timeout 30 --max-time 600 "$url" -o "$work/download"
    # Gitiles serves a base64-encoded blob. Hash the decoded binary.
    if [[ "$url" == *'?format=TEXT' ]]; then
        base64 -D < "$work/download" > "$work/decoded"
        mv "$work/decoded" "$work/download"
    fi
    if ! matches "$work/download" "$hash"; then
        echo "SHA-256 mismatch for ${file##*/}" >&2
        exit 1
    fi
    mv "$work/download" "$file"
}

fetch 'https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_aarch64_mac_hotspot_21.0.13.1_2.tar.gz' \
    "$cache/jdk.tar.gz" 48067f2b7c958ed104a9d8a5749be7d25220b0a356b4d2d1bcfaab3e16ad0b14
base=https://android.googlesource.com/platform/prebuilts/sdk/+/3af7c93524be6f51e092b87b17f009f13ee98b43
tools=$cache/build-tools/35.0.0
fetch "$base/35/public/android.jar?format=TEXT" "$cache/platforms/android-35/android.jar" \
    ee568219aa3754977207a8fd849fdbf3a299658dd26dd0907d39ca830587f8aa
fetch "$base/tools/darwin/bin/aapt2?format=TEXT" "$tools/aapt2" \
    3c5920804724dfe9a43e0dbf1f5b5dcbf08c4a2e829bebdaa04d38bfe7d7ada4
fetch "$base/tools/darwin/lib/d8.jar?format=TEXT" "$tools/lib/d8.jar" \
    875fab053a6d1bce99751d7a529fa7f80e408550275a2919d76fa4cea56d5819
fetch "$base/tools/darwin/lib/apksigner.jar?format=TEXT" "$tools/lib/apksigner.jar" \
    9469c60e5e40fc5c44a2f2338509cb6600cdf065e9b50f9fa3ca6c5be5bae6a9
chmod u+x "$tools/aapt2"
mkdir "$work/jdk"
tar -xzf "$cache/jdk.tar.gz" --strip-components=1 -C "$work/jdk"

# build.sh supports an SDK directory as well as a Linux source checkout.
unset SDK
export JAVA_HOME="$work/jdk/Contents/Home" ANDROID_HOME="$cache"
export PATH="$JAVA_HOME/bin:$PATH"

verify_apk() {
    local file=$1 package=$2
    java -jar "$tools/lib/apksigner.jar" verify --verbose "$file"
    unzip -tq "$file" classes.dex >/dev/null
    "$tools/aapt2" dump badging "$file" > "$work/badging"
    grep -Fq "package: name='$package'" "$work/badging"
    "$tools/aapt2" dump xmltree "$file" --file AndroidManifest.xml > "$work/manifest"
}

bash "$here/build.sh" "$cache/lab"
apk=$cache/lab/ask.apk
verify_apk "$apk" works.forma.ask
grep -F "launchable-activity: name='works.forma.ask.Ask'" "$work/badging"
for entry in android.intent.action.{ASSIST,PROCESS_TEXT,SEND} android.service.quicksettings.action.QS_TILE; do
    grep -Fq "\"$entry\"" "$work/manifest" || { echo "Missing $entry" >&2; exit 1; }
done
echo "Verified lab APK at $apk"

if [[ ${1:-} == --all || ${1:-} == --replay ]]; then
    # build-lab.sh runs the JVM tests before packaging. Reading has an
    # explicit activity only, so checking for a launcher would reject it.
    for lab in home reading; do
        bash "$here/../build-lab.sh" "$work/labs" "$lab"
        # The Linux build uses ephemeral signing keys. Give each Mac lab a
        # stable, private test key so adb install -r can preserve progress.
        key="$cache/lab/$lab.p12"
        if [[ ! -e "$key" ]]; then
            keytool -genkeypair -keystore "$key" -alias lab -keyalg RSA \
                -storepass disposable -dname "CN=Lab $lab" -validity 30
        fi
        java -jar "$tools/lib/apksigner.jar" sign --ks "$key" --ks-pass pass:disposable \
            "$work/labs/$lab.apk"
        verify_apk "$work/labs/$lab.apk" "works.forma.$lab"
        case "$lab" in
            home) grep -Fq '"android.intent.category.HOME"' "$work/manifest" ;;
            reading) grep -Fq '".Board"' "$work/manifest" ;;
        esac
    done
    mv "$work/labs/"*.apk* "$cache/lab/"
    echo "Verified Home and Reading APKs at $cache/lab/"
fi

if [[ ${1:-} == --replay ]]; then
    # Exercise recorded edits through Luau and the Java journal. No emulator,
    # Android bindings, model service or fresh inference is involved.
    for tool in cmake c++ git; do
        command -v "$tool" >/dev/null || { echo "Install $tool to run --replay" >&2; exit 2; }
    done
    bench="$here/../eval/home"
    records="$bench/../results/recovery-f8e7c5c"
    (cd "$records" && shasum -a 256 -c SHA256SUMS)
    rev=$(cd "$here/.." && python3 -B -c 'from verify import REV; print(REV)')
    probe="$cache/recipe-$rev"
    # A failed first fetch must not leave a half-created checkout in the cache.
    if [[ ! -d "$probe/luau" ]]; then
        git init -q "$work/luau"
        git -C "$work/luau" fetch --depth=1 https://github.com/luau-lang/luau.git "$rev"
        git -C "$work/luau" checkout --detach "$rev"
        mkdir -p "$probe"
        mv "$work/luau" "$probe/luau"
    fi
    bash "$bench/build-probe.sh" "$probe"
    for author in local grounded; do
        echo "Replaying $author with the compiled recipe"
        python3 -B "$bench/one_correction.py" --author "$author" --probe "$probe" \
            --replay "$records/$author.jsonl"
        python3 -B "$bench/one_correction.py" --author "$author" --probe "$probe" \
            --suite surfaces --replay "$records/surfaces-$author.jsonl"
    done
fi
