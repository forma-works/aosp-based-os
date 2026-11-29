#!/usr/bin/env bash
set -euxo pipefail
sudo apt-get update
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y git-core gnupg flex bison build-essential zip curl zlib1g-dev libc6-dev-i386 x11proto-dev libx11-dev lib32z1-dev libgl1-mesa-dev libxml2-utils xsltproc unzip fontconfig rsync tmux npm devscripts equivs config-package-dev debhelper-compat golang
mkdir -p "$HOME/.local/bin"
curl -fsSL https://storage.googleapis.com/git-repo-downloads/repo -o "$HOME/.local/bin/repo"
chmod +x "$HOME/.local/bin/repo"
export PATH="$HOME/.local/bin:$PATH"
if [[ "${1:-}" == --host-only ]]; then
  exit 0
fi
mkdir -p "$HOME/aosp"
cd "$HOME/aosp"
repo init --partial-clone --no-use-superproject -b android-latest-release -u https://android.googlesource.com/platform/manifest </dev/null
repo sync -c -j8
repo manifest -r -o "$HOME/aosp-manifest.xml"
