#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
workspace=$(cd -- "${1:?Usage: install-workspace-notes.sh AOSP_ROOT}" && pwd)
notes_dir="$HOME/project-notes"

if [[ ! -d "$workspace/.repo" ]]; then
  printf 'Initialize an AOSP workspace at %s first.\n' "$workspace" >&2
  exit 1
fi

for destination in "$workspace/AGENTS.md" "$notes_dir/Project.txt" "$notes_dir/malleable-smartphone-os-notes.html"; do
  if [[ -e "$destination" || -L "$destination" ]]; then
    if ! cmp -s -- "$project_dir/${destination##*/}" "$destination"; then
      printf 'Existing file differs. Merge your edits before installing %s.\n' "$destination" >&2
      exit 1
    fi
  fi
done

mkdir -p -- "$notes_dir"
cp --update=none -- "$project_dir/AGENTS.md" "$workspace/AGENTS.md"
cp --update=none -- "$project_dir/Project.txt" "$notes_dir/Project.txt"
cp --update=none -- "$project_dir/malleable-smartphone-os-notes.html" "$notes_dir/malleable-smartphone-os-notes.html"
