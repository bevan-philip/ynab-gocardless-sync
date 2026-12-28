#!/bin/bash
# Installs what it takes to build and test this app on Ubuntu 24.04 (x86-64): Blood in ~/.blood, and
# with sudo, Clang, the libraries that Blood's windows use, and wgpu-native in /usr/local.
set -euo pipefail

BLOOD_VERSION=0.0.25
BLOOD_INSTALLER_SHA256=274a4dcb8b763c0f565110f77aa764f26b1d46dd071cbed569ecf195ede8adb3
WGPU_VERSION=v29.0.1.1
WGPU_SHA256=95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a

SUDO=$([ "$(id -u)" = 0 ] || echo sudo)
downloads=$(mktemp -d)
trap 'rm -rf "$downloads"' EXIT

$SUDO apt-get update -q
$SUDO apt-get install -y -q clang-19 curl unzip \
    libfontconfig-dev libfreetype-dev libharfbuzz-dev libwayland-dev libxkbcommon-dev \
    libx11-dev libx11-xcb-dev libxcb1-dev libxcb-cursor-dev libxcb-image0-dev libxcb-keysyms1-dev \
    libxcb-randr0-dev libxcb-shm0-dev libxcb-xfixes0-dev libxcb-xkb-dev libxkbcommon-x11-dev

curl -fsSL -o "$downloads/wgpu.zip" \
    "https://github.com/gfx-rs/wgpu-native/releases/download/$WGPU_VERSION/wgpu-linux-x86_64-release.zip"
echo "$WGPU_SHA256  $downloads/wgpu.zip" | sha256sum --check --quiet
unzip -q "$downloads/wgpu.zip" -d "$downloads/wgpu"
$SUDO mkdir -p /usr/local/include /usr/local/lib
$SUDO cp -r "$downloads/wgpu/include/webgpu" /usr/local/include/
$SUDO cp "$downloads/wgpu/lib/libwgpu_native.so" /usr/local/lib/
$SUDO ldconfig

curl -fsSL -o "$downloads/install-blood.sh" \
    "https://raw.githubusercontent.com/anomalyco/blood/v$BLOOD_VERSION/tools/install/install.sh"
echo "$BLOOD_INSTALLER_SHA256  $downloads/install-blood.sh" | sha256sum --check --quiet
bash "$downloads/install-blood.sh" --version "$BLOOD_VERSION"

# `--frozen` builds do not download packages
cd "$(dirname "$0")/.."
"$HOME/.blood/bin/blood" pkg fetch
