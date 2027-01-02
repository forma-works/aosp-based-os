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

To include the compiled Home recipe and the recorded one-correction experiments, use the following command. It includes the three APK checks. Install Git, CMake and a C++17 compiler first.

~~~sh
bash experiments/luau-device/ask/mac-check.sh --replay
~~~

This mode downloads the same pinned Luau source as the Android probe, builds the compiler and VM for the Mac and reuses the checkout on later runs. It verifies checksums for four synthetic recordings. Each author has 132 requests and 24 cases testing where a change belongs. The [preview check](../eval/home/PreviewProbe.java) exercises the actual Java layout and journal in memory. It checks retained counts and ticks, discarding changes, saving, reopening and undo. A completed replay means the recordings were evaluated successfully. Check the printed counts for how often a response actually satisfied the request.

The first run downloads about 245 MiB of tools from [Eclipse Temurin 21](https://github.com/adoptium/temurin21-binaries/releases/tag/jdk-21.0.13.1%2B2) and the [pinned Android source repository](https://android.googlesource.com/platform/prebuilts/sdk/+/3af7c93524be6f51e092b87b17f009f13ee98b43/). Every run checks the SHA-256 digests. The tools stay in this checkout’s ignored `.forma-cache/native` directory. Set `FORMA_CACHE` to choose another cache root. The script makes no system installation and subsequent builds can run offline.

The check writes `lab/ask.apk` under that directory. With `--all`, it also writes `lab/home.apk` and `lab/reading.apk`. Keep the three disposable keys in `lab/*.p12` private. Mac builds reuse a separate key per APK so that `adb install -r` can update a previous build from the same cache. If a guest already has an APK from a different key, switch to a fresh guest to preserve existing data. Use synthetic data on an emulator or Cuttlefish guest only.

None of these checks needs a cloud VM or a model server. The replay has no Android device bindings and does not run new inference. Verifying the UI still requires a running Android guest. See [Ask Forma on Apple silicon](MAC.md) for the local model, text-only test client and Android listener.
