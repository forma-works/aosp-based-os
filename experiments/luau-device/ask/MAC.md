# Ask Forma on Apple silicon

Use the Mac to try questions, follow-ups and proposed actions without a VM. The command-line client simulates the current app. It cannot change a phone or open an app. Use Python 3.9+ and open `scripts/Ask-Forma.command` in Finder or run the following from the repository root.

~~~sh
ask=experiments/luau-device/ask
bash "$ask/mac-model.sh" python3 -B "$ask/chat.py" --app Clock
~~~

Try “Open Calendar” and “Actually, Files”. The proposal changes while the simulated foreground app stays the same. Enter `/app Files` and ask “Show notification settings for this app”. Use `/share` followed by a line of sample text to give Forma something to summarize. While an excerpt is attached, Forma can only reply with text. Enter `/clear` to remove prior turns and shared text, or `/quit` to stop.

For a single question, append `--prompt "Why is the sky blue?"` to the launch command. To use the Android interface instead, follow the [native APK build](MAC-NATIVE.md). Once the Ask APK is running on an attached disposable emulator, replace the chat command with the lab listener.

~~~sh
bash "$ask/mac-model.sh" python3 -B "$ask/listen.py" --serial "${ANDROID_SERIAL:?Choose a disposable guest}"
~~~

The first launch downloads llama.cpp b13735 and the Qwen3 4B Q4_K_M weights, about 2.5 GB total. The default cache is the ignored `.forma-cache` directory in this checkout. Set `FORMA_CACHE` to an absolute path to reuse a different cache. The script checks both SHA-256 digests on every run. Matching files allow offline use.

The server runs on CPU with three threads and listens on `127.0.0.1:18085` while the command runs. Keep this port private and use synthetic data. Run one client at a time. Ctrl+C stops the client and server. The downloaded files remain available.
