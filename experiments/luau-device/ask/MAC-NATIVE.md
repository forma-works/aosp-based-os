# Build the Ask Forma test APK on Apple silicon

From the repository root, run the following command.

~~~sh
bash experiments/luau-device/ask/mac-check.sh
~~~

The script uses the same [Android build](build.sh) as the Linux lab. It compiles the Java code against the public API 35 signatures, packages resources and DEX, signs a debuggable APK and verifies the signature. It checks the packaged launcher, Assist, text selection, text sharing and Quick Settings tile declarations.

The first run downloads about 245 MiB of tools from [Eclipse Temurin 21](https://github.com/adoptium/temurin21-binaries/releases/tag/jdk-21.0.13.1%2B2) and the [pinned Android source repository](https://android.googlesource.com/platform/prebuilts/sdk/+/3af7c93524be6f51e092b87b17f009f13ee98b43/). Every run checks the SHA-256 digests. The tools stay in this checkout’s ignored `.forma-cache/native` directory. Set `FORMA_CACHE` to choose another cache root. The script makes no system installation and subsequent builds can run offline.

The check writes `lab/ask.apk` under that directory. Keep `lab/lab.p12` private. This disposable signing key is reused for updates to the same test guest. Use synthetic data on an emulator or Cuttlefish guest only.

This check runs without a VM. Verifying how the sheet opens over a real app or handles selected text still requires a running Android guest. See [Ask Forma on Apple silicon](MAC.md) for the local model, text-only test client and Android listener.
