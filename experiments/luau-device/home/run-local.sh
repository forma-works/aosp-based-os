#!/usr/bin/env bash
# The model sees only controlled lab prompts. Stop the loopback server on every exit.
set -euo pipefail
out=${RUNNER_TEMP:?Use a disposable Linux runner}/forma-model
mkdir -p "$out"
fetch() {
  curl --proto '=https' --proto-redir '=https' --fail --location --silent --show-error \
    --retry 2 --max-time 300 "$1" -o "$out/$2"
  echo "$3  $out/$2" | sha256sum --check
}
fetch https://github.com/ggml-org/llama.cpp/releases/download/b13735/llama-b13735-bin-ubuntu-x64.tar.gz \
  engine.tar.gz 225f8bc8050b5a897390e2d686dff5c61603c1f830351d2c2563855ad09f9dd5
fetch https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf \
  weights.gguf 7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5
tar -xzf "$out/engine.tar.gz" -C "$out"
server=$(find "$out" -type f -name llama-server -print -quit)
test -x "$server"
export LD_LIBRARY_PATH="$(dirname "$server")"
"$server" -m "$out/weights.gguf" --host 127.0.0.1 --port 18085 --ctx-size 4096 \
  --parallel 1 --jinja --reasoning off --threads 3 > "$out/server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in {1..60}; do
  if ! kill -0 "$pid"; then tail -25 "$out/server.log"; exit 1; fi
  if curl --noproxy '*' -fs http://127.0.0.1:18085/health >/dev/null; then
    "$@"
    exit 0
  fi
  sleep 1
done
tail -25 "$out/server.log"
exit 1
