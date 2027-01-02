#!/bin/bash
# Also works when double-clicked in Finder, regardless of the initial directory.
set -euo pipefail
ask=$(cd "$(dirname "$0")/../experiments/luau-device/ask" && pwd)
echo "Starting Ask Forma on this Mac with sample app names. No phone is connected."
exec /bin/bash "$ask/mac-model.sh" python3 -B "$ask/chat.py" "$@"
