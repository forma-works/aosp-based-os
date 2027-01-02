# Build the Forma test APKs on Apple silicon

From the repository root, run the default check for Ask Forma.

~~~sh
bash experiments/luau-device/ask/mac-check.sh
~~~

The script uses the same [Android build](build.sh) as the Linux lab. It compiles the Java code against the public API 35 signatures, packages resources and DEX, signs a debuggable APK and verifies the signature. It checks the packaged launcher, Assist, text selection, text sharing and Quick Settings tile declarations.

To include the Home and Reading labs in the same check, run this command.

~~~sh
bash experiments/luau-device/ask/mac-check.sh --all
~~~

The [shared lab build](../build-lab.sh) runs the existing JVM tests for Home layout and progress, expense reporting and Reading session state. The Mac check verifies each APK’s signature, DEX and package name. It also checks the Home role declaration and Reading’s `.Board` activity. Reading has no launcher icon.

The first run downloads about 245 MiB of tools from [Eclipse Temurin 21](https://github.com/adoptium/temurin21-binaries/releases/tag/jdk-21.0.13.1%2B2) and the [pinned Android source repository](https://android.googlesource.com/platform/prebuilts/sdk/+/3af7c93524be6f51e092b87b17f009f13ee98b43/). Every run checks the SHA-256 digests. The tools stay in this checkout’s ignored `.forma-cache/native` directory. Set `FORMA_CACHE` to choose another cache root. The script makes no system installation and subsequent builds can run offline.

The check writes `lab/ask.apk` under that directory. With `--all`, it also writes `lab/home.apk` and `lab/reading.apk`. Keep the three disposable keys in `lab/*.p12` private. Mac builds reuse a separate key per APK so that `adb install -r` can update a previous build from the same cache. If a guest already has an APK from a different key, switch to a fresh guest to preserve existing data. Use synthetic data on an emulator or Cuttlefish guest only.

This check runs without a VM. It covers the Java labs and excludes the native Luau runner, model and OS image. Verifying the UI still requires a running Android guest. See [Ask Forma on Apple silicon](MAC.md) for the local model, text-only test client and Android listener.
