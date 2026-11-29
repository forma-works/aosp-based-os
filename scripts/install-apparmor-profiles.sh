#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
workspace=$(cd -- "${1:?Usage: install-apparmor-profiles.sh AOSP_ROOT}" && pwd -P)
if [[ ! -d "$workspace/.repo" ]]; then
  printf 'Initialize an AOSP workspace at %s first.\n' "$workspace" >&2
  exit 1
fi

for tool in nsjail crosvm; do
  profile=$(mktemp)
  trap 'rm -f -- "$profile"' EXIT
  while IFS= read -r line; do
    printf '%s\n' "${line//@AOSP_ROOT@/$workspace}"
  done < "$project_dir/apparmor/aosp-$tool.in" > "$profile"
  sudo apparmor_parser -Q -K "$profile"
  sudo install -m 0644 "$profile" "/etc/apparmor.d/aosp-$tool"
  sudo apparmor_parser -r "/etc/apparmor.d/aosp-$tool"
  rm -f -- "$profile"
done
