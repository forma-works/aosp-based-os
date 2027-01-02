#!/bin/bash
# Run one command with the lab's local Qwen model on an Apple silicon Mac.
set -euo pipefail
if [[ $# == 0 || $(uname -sm) != "Darwin arm64" ]]; then
    echo "Usage on Apple silicon: bash mac-model.sh COMMAND [ARGUMENT ...]" >&2
    exit 2
fi

umask 077
root=$(cd "$(dirname "$0")/../../.." && pwd)
cache=${FORMA_CACHE:-"$root/.forma-cache"}
mkdir -p "$cache"
work=$(mktemp -d "$cache/.run.XXXXXXXX")
server_pid=
client_pid=
cleanup() {
    for pid in "$client_pid" "$server_pid"; do
        if [[ -n "$pid" ]]; then
            kill "$pid" 2>/dev/null || true
            wait "$pid" 2>/dev/null || true
        fi
    done
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

matches() {
    local sum
    sum=$(/usr/bin/openssl dgst -sha256 < "$1") || return 1
    [[ ${sum##* } == "$2" ]]
}

fetch() {
    local url=$1 digest=$2 name=${1##*/}
    if [[ -f "$cache/$name" ]] && matches "$cache/$name" "$digest"; then
        return
    fi
    echo "Downloading $name…" >&2
    curl --proto '=https' --proto-redir '=https' --fail --location --silent --show-error \
        --retry 2 --connect-timeout 30 --max-time 1800 "$url" -o "$work/$name"
    if ! matches "$work/$name" "$digest"; then
        echo "SHA-256 mismatch for $name" >&2
        exit 1
    fi
    mv "$work/$name" "$cache/$name"
}

fetch https://github.com/ggml-org/llama.cpp/releases/download/b13735/llama-b13735-bin-macos-arm64.tar.gz \
    2a8e235b089ba4153fda75624be15b431543e180b1824c9f8c4ea7cc7567d578
fetch https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf \
    7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5

# Fail before sending a prompt if another process already owns our endpoint.
python3 -B - <<'PY'
import socket
with socket.socket() as test:
    test.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        test.bind(("127.0.0.1", 18085))
    except OSError as error:
        raise SystemExit(f"Cannot use 127.0.0.1:18085 ({error})")
PY
tar -xzf "$cache/llama-b13735-bin-macos-arm64.tar.gz" -C "$work"
"$work/llama-b13735/llama-server" -m "$cache/Qwen3-4B-Q4_K_M.gguf" \
    --host 127.0.0.1 --port 18085 --ctx-size 4096 --parallel 1 --jinja --reasoning off \
    --device none -ngl 0 --threads 3 --no-webui --no-cors-credentials \
    --cors-origins http://127.0.0.1:18085 >"$work/server.log" 2>&1 &
server_pid=$!
for i in {1..60}; do
    if ! kill -0 "$server_pid" 2>/dev/null; then break; fi
    if curl --noproxy '*' -fs --max-time 2 http://127.0.0.1:18085/health >/dev/null; then
        # A background command with explicit stdin lets Bash handle signals during wait.
        "$@" <&0 &
        client_pid=$!
        result=0
        wait "$client_pid" || result=$?
        client_pid=
        exit "$result"
    fi
    sleep 1
done
echo "The local model did not start." >&2
tail -15 "$work/server.log" >&2
exit 1
