#!/bin/sh
# SPDX-License-Identifier: MIT
# Copies the PS2SDK memory card, controller, multitap and sound modules that the ROM packs
# (modules/ps2sdk/README.md) out of a pinned ps2dev image, with PS2SDK's license,
# and records their SHA-256 sums.
set -eu

image=${PS2DEV_IMAGE:-ps2dev/ps2dev@sha256:252bd30657839385a58774d1a622ed78c73f1d3c31956e3827e451fa0d92dccb}
out=$(cd "$(dirname "$0")/.." && pwd)/modules/ps2sdk

command -v docker >/dev/null 2>&1 || { echo "update-ps2sdk-modules: docker is required" >&2; exit 1; }
mkdir -p "$out"
docker run --rm -v "$out:/out" "$image" sh -c '
	set -e
	cd "$PS2SDK/iop/irx"
	cp sio2man.irx mcman.irx mcman-old.irx mcserv.irx mcserv-old.irx padman.irx padman-old.irx \
		mtapman.irx mtapman-1400.irx libsd.irx /out/
	cp "$PS2SDK/LICENSE" /out/LICENSE
	chown "$1" /out/*' sh "$(id -u):$(id -g)"
cd "$out"
if command -v sha256sum >/dev/null 2>&1; then
	sha256sum ./*.irx > SHA256SUMS
else
	shasum -a 256 ./*.irx > SHA256SUMS
fi
echo "update-ps2sdk-modules: copied from $image"
