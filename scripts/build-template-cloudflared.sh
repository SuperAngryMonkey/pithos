#!/usr/bin/env bash
# Build a new golden LXC template image with cloudflared installed alongside
# Tailscale. Runs on a Proxmox host. Works on a scratch full clone so the
# current template is never touched; the caller swaps it in afterwards.
#
# cloudflared is installed but NOT configured: no tunnel, no token, no
# service unit. Each clone gets its own tunnel at provision time
# (`cloudflared service install <token>`), so clones never share an identity.
set -euo pipefail

SRC=${1:-9000}
BUILD=${2:-9010}
STORAGE=${STORAGE:-local-zfs}

echo "== clone $SRC -> $BUILD"
pct clone "$SRC" "$BUILD" --full --hostname tmpl-build --storage "$STORAGE"
pct start "$BUILD"

echo "== wait for network"
for i in $(seq 1 30); do
  if pct exec "$BUILD" -- getent hosts pkg.cloudflare.com >/dev/null 2>&1; then break; fi
  sleep 2
done
pct exec "$BUILD" -- getent hosts pkg.cloudflare.com >/dev/null

echo "== install cloudflared"
pct exec "$BUILD" -- bash -euo pipefail -c '
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq curl ca-certificates >/dev/null
  install -d -m 0755 /usr/share/keyrings
  curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg -o /usr/share/keyrings/cloudflare-main.gpg
  echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" \
    > /etc/apt/sources.list.d/cloudflared.list
  apt-get update -qq
  apt-get install -y -qq cloudflared >/dev/null
  echo "cloudflared: $(cloudflared --version)"
  echo "tailscale:   $(tailscale version | head -1)"
  echo "debian:      $(cat /etc/debian_version)"
'

echo "== scrub per-instance state"
pct exec "$BUILD" -- bash -euo pipefail -c '
  systemctl stop tailscaled || true
  # Back to the template baseline: empty state, no logs, no identity.
  printf "{}" > /var/lib/tailscale/tailscaled.state
  find /var/lib/tailscale -name "tailscaled.log*.txt" -delete
  find /etc/ssh -name "ssh_host_*" -delete
  : > /etc/machine-id
  find /var/lib/dbus -name machine-id -delete 2>/dev/null || true
  find /root -maxdepth 1 -name ".bash_history" -delete
  apt-get clean
  journalctl --rotate >/dev/null 2>&1 || true
  journalctl --vacuum-time=1s >/dev/null 2>&1 || true
  echo tailscale-tmpl > /etc/hostname
  test -z "$(ls /etc/cloudflared 2>/dev/null)" && echo "cloudflared: unconfigured (good)"
  systemctl list-unit-files | grep -q "^cloudflared" && echo "WARN: cloudflared unit present" || echo "cloudflared: no service unit (good)"
'

pct stop "$BUILD"
echo "== build $BUILD ready"
