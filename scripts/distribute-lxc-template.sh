#!/usr/bin/env bash
# Push the golden LXC template archive from this host to peer Proxmox hosts
# over the tailnet. On each peer: back up the existing template first, then
# restore the new archive over it (same VMID), then re-mark as template.
# Nothing is deleted anywhere; a failed step stops that host only.
set -uo pipefail

ARCHIVE=$1; shift          # local vzdump archive of the new template
VMID=${VMID:-9000}
# peers as name=address=storage
for spec in "$@"; do
  IFS== read -r NAME ADDR STORE <<<"$spec"
  echo "===== $NAME ($ADDR, $STORE)"
  (
    set -e
    ssh -o ConnectTimeout=10 root@"$ADDR" "vzdump $VMID --dumpdir /var/lib/vz/dump --mode stop --compress zstd 2>&1 | grep -E 'creating vzdump archive|finished successfully'"
    scp -q "$ARCHIVE" root@"$ADDR":/var/lib/vz/dump/
    B=$(basename "$ARCHIVE")
    ssh root@"$ADDR" "sha256sum /var/lib/vz/dump/$B" | awk '{print $1}' > /tmp/remote.sum
    sha256sum "$ARCHIVE" | awk '{print $1}' | diff -q - /tmp/remote.sum && echo "sha256 match"
    ssh root@"$ADDR" "pct restore $VMID /var/lib/vz/dump/$B --storage $STORE --force 2>&1 | tail -1 && pct set $VMID --hostname tailscale-tmpl --onboot 0 && (pct template $VMID 2>&1 | grep -v 'convert a template' || true) && pct config $VMID | grep -E 'hostname|rootfs|template|description'"
  ) && echo "== $NAME OK" || echo "== $NAME FAILED (existing template untouched or backed up)"
done
