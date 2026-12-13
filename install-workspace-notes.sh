#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
workspace=$(cd -- "${1:?Usage: install-workspace-notes.sh AOSP_ROOT}" && pwd)
notes_dir="$HOME/project-notes"

if [[ ! -d "$workspace/.repo" ]]; then
  printf 'Initialize an AOSP workspace at %s first.\n' "$workspace" >&2
  exit 1
fi

destinations=("$workspace/AGENTS.md" "$notes_dir/project.md" "$notes_dir/concept-notes.html")
sources=("$project_dir/AGENTS.md" "$project_dir/docs/project.md" "$project_dir/docs/concept-notes.html")

# Check every destination before modifying any of them.
for i in "${!sources[@]}"; do
  source=${sources[i]}
  destination=${destinations[i]}
  if [[ ! -f "$source" ]]; then
    printf 'Missing source file %s.\n' "$source" >&2
    exit 1
  fi
  if [[ -e "$destination" || -L "$destination" ]] && ! cmp -s -- "$source" "$destination"; then
    printf 'Existing file differs. Merge your edits before installing %s.\n' "$destination" >&2
    exit 1
  fi
done

mkdir -p -- "$notes_dir"
for i in "${!sources[@]}"; do
  ln -sfn -- "${sources[i]}" "${destinations[i]}"
done
