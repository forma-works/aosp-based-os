#!/usr/bin/env bash
set -euo pipefail
exec bash "$(dirname "$0")/../build-lab.sh" "$1" reading
