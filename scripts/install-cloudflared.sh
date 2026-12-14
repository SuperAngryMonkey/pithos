#!/usr/bin/env bash
# Install cloudflared from Cloudflare's apt repo WITHOUT configuring it:
# no tunnel, no token, no service unit. Idempotent: hosts that already have
# cloudflared are reported (with any running tunnel) and left untouched.
set -eu
S=""; [ "$(id -u)" = 0 ] || S="sudo -n"
. /etc/os-release 2>/dev/null || true
if ! command -v apt-get >/dev/null 2>&1; then echo "SKIP no apt (${ID:-unknown})"; exit 0; fi
if command -v cloudflared >/dev/null 2>&1; then
  st=$(systemctl is-active cloudflared 2>/dev/null || true)
  echo "ALREADY $(cloudflared --version 2>&1 | awk '{print $3}') service=$st"; exit 0
fi
export DEBIAN_FRONTEND=noninteractive
command -v curl >/dev/null 2>&1 || { $S apt-get update -qq; $S apt-get install -y -qq curl ca-certificates >/dev/null; }
$S install -d -m 0755 /usr/share/keyrings
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | $S tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" \
  | $S tee /etc/apt/sources.list.d/cloudflared.list >/dev/null
$S apt-get update -qq -o Dir::Etc::sourcelist=sources.list.d/cloudflared.list -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0
$S apt-get install -y -qq cloudflared >/dev/null
unit=$(systemctl list-unit-files 2>/dev/null | grep -c '^cloudflared' || true)
echo "INSTALLED $(cloudflared --version 2>&1 | awk '{print $3}') ${VERSION_CODENAME:-?}/$(dpkg --print-architecture) units=$unit"
