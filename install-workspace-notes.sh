#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
workspace=$(cd -- "${1:?Usage: install-workspace-notes.sh AOSP_ROOT}" && pwd)
notes_dir="$HOME/project-notes"

if [[ ! -d "$workspace/.repo" ]]; then
  printf 'Initialize an AOSP workspace at %s first.\n' "$workspace" >&2
  exit 1
fi

concept_source="$project_dir/docs/concept-notes.html"
concept_note="$notes_dir/malleable-smartphone-os-notes.html"

check_destination() {
  local source=$1 destination=$2
  if [[ -e "$destination" || -L "$destination" ]] && ! cmp -s -- "$source" "$destination"; then
    printf 'Existing file differs. Merge your edits before installing %s.\n' "$destination" >&2
    exit 1
  fi
}

check_destination "$project_dir/AGENTS.md" "$workspace/AGENTS.md"
check_destination "$project_dir/Project.txt" "$notes_dir/Project.txt"
check_destination "$concept_source" "$concept_note"

mkdir -p -- "$notes_dir"
cp --update=none -- "$project_dir/AGENTS.md" "$workspace/AGENTS.md"
cp --update=none -- "$project_dir/Project.txt" "$notes_dir/Project.txt"
if [[ $(readlink -- "$concept_note" || true) != "$concept_source" ]]; then
  ln -sfn -- "$concept_source" "$concept_note"
fi
