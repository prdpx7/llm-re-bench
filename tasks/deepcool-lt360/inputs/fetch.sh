#!/bin/sh
# Download the DeepCool installers this task uses, from DeepCool's own servers
# (the "DeepCreative" app on https://www.deepcool.com/downloadpage/), and verify them.
set -eu
cd "$(dirname "$0")"
for v in 1.2.12 1.2.17; do
  f="DeepCool-$v-setup.exe"
  if [ ! -f "$f" ]; then
    curl -fL --retry 3 -o "$f.part" "https://deepcool.io/downloads/$f"
    mv "$f.part" "$f"
  fi
done
sha256sum -c SHA256SUMS
