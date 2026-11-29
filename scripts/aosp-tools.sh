#!/usr/bin/env bash
set -euxo pipefail
for attempt in $(seq 1 120); do
  if test -x "$HOME/.local/bin/repo"; then break; fi
  sleep 5
done
test -x "$HOME/.local/bin/repo"
if [[ "${1:-}" != --cuttlefish-only ]]; then
  sudo npm install -g @openai/codex
  codex --version
fi
cd "$HOME"
if [[ ! -d android-cuttlefish/.git ]]; then
  git clone https://github.com/google/android-cuttlefish.git
fi
cd android-cuttlefish
git checkout --detach 2673849160fb98622b782a2a49faca6866db4c58
tools/buildutils/build_packages.sh
sudo env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -y ./cuttlefish-base_*.deb ./cuttlefish-user_*.deb
sudo usermod -aG kvm,cvdnetwork,render "$USER"
