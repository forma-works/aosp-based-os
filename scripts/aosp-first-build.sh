#!/usr/bin/env bash
set -eo pipefail
while [ ! -s "$HOME/aosp-manifest.xml" ]; do
  if ! pgrep -f '^bash .*aosp-setup[.]sh$' >/dev/null; then
    echo 'Source setup ended before producing the revision manifest. See ~/aosp-setup.log.' >&2
    exit 1
  fi
  sleep 30
done
cd "$HOME/aosp"
source build/envsetup.sh
lunch aosp_cf_x86_64_only_phone-aosp_current-userdebug
m
