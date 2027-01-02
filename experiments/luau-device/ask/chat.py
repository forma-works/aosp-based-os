"""Talk to the Ask Forma router on this computer using synthetic app context."""
import argparse
import http.client
import sys

import router


APPS = ["Calculator", "Calendar", "Camera", "Clock", "Contacts", "Files",
        "Messages", "Phone", "Settings"]
HELP = """Ask Forma • simulated Android context. Actions are proposals only.
Use test data. Questions go to the local model on port 18085.
Try “What is this app for?” or “Open Wi-Fi settings”.
/app Files changes apps. /app lists examples. /share TEXT attaches one line.
/clear clears text and turns. /quit exits. /help repeats this guide."""


def plain(text):
    # A model response must not be able to issue terminal control sequences.
    return "".join(c for c in text if c.isprintable() or c == "\n")


def turn(prompt, app, shared, history):
    if not prompt.strip() or len(prompt) > 500:
        print("Enter a question of 1–500 characters.", file=sys.stderr)
        return 2
    apps = APPS if app.casefold() in {name.casefold() for name in APPS} else [*APPS, app]
    # Use the same two paths as router.route, but surface a broken model as a
    # failed smoke test, distinct from a legitimate unsupported request.
    result = router.direct(prompt, app, apps)
    if result is None:
        try:
            result = router.converse(dict(prompt=prompt, app=app, shared=shared,
                                          history=history[:], apps=apps))
        except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError,
                IndexError, RecursionError):
            print("Local model unavailable or invalid reply. Check llama.cpp at 127.0.0.1:18085.",
                  file=sys.stderr)
            return 3
    kind = result["kind"]
    label = {"answer": "Forma", "unsupported": "Unsupported"}.get(kind, "Proposal only")
    print(f"{label} › {plain(result['text'])}")
    history.append({"user": prompt, "answer": result["text"]})
    del history[:-3]
    return 0


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", default="Clock", help="simulated foreground app (default Clock)")
    parser.add_argument("--share", default="", help="synthetic text for the model")
    parser.add_argument("--prompt", help="ask once, then exit (status 3 for inference errors)")
    opts = parser.parse_args(args)
    app, shared, history = opts.app.strip(), opts.share, []
    if not app.isprintable() or not 1 <= len(app) <= 100:
        parser.error("--app must be a label of 1–100 printable characters")
    if len(shared) > 2000:
        parser.error("--share accepts up to 2000 characters")
    if opts.prompt is not None:
        return turn(opts.prompt, app, shared, history)

    print(HELP)
    while True:
        try:
            line = input(f"[{app}{' + text' if shared else ''}] You › ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        if not line.startswith("/"):
            turn(line, app, shared, history)
            continue
        cmd, _, value = line.partition(" ")
        value = value.strip()
        if cmd in ("/quit", "/exit", "/stop"):
            return 0
        if cmd == "/app" and not value:
            print("Simulated apps › " + ", ".join(APPS))
        elif cmd == "/app" and (len(value) > 100 or not value.isprintable()):
            print("App labels take up to 100 printable characters.")
        elif cmd == "/share" and len(value) > 2000:
            print("Shared text takes up to 2000 characters.")
        elif cmd in ("/app", "/share", "/clear", "/reset"):
            if cmd == "/app":
                app = value
            shared = value if cmd == "/share" else ""
            history.clear()
            print("New conversation." + (" Shared text attached." if shared else ""))
        else:
            print(HELP)


if __name__ == "__main__":
    sys.exit(main())
