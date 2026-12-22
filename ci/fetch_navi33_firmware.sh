#!/bin/sh
set -eu

tag=20261019
base="https://gitlab.com/kernel-firmware/linux-firmware/-/raw/$tag"
mkdir -p build/firmware33
while read -r hash name; do
    [ -n "$name" ] || continue
    curl --fail --location --retry 3 --silent --show-error \
        "$base/amdgpu/$name" -o "build/firmware33/$name"
done < ci/firmware-20261019.sha256
curl --fail --location --retry 3 --silent --show-error \
    "$base/LICENSES/LICENSE.amdgpu" -o build/firmware33/LICENSE.amdgpu
(cd build/firmware33 && shasum -a 256 -c ../../ci/firmware-20261019.sha256)
