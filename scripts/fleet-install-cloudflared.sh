#!/usr/bin/env bash
# Run install-cloudflared.sh on every listed host in parallel from the Mac.
# Tries the ssh-config default user first, then root@ if Tailscale SSH refuses.
DIR=$(cd "$(dirname "$0")" && pwd)
LOG=${LOG:-/tmp/cf-install.log}
: > "$LOG"
for h in "$@"; do
  (
    out=$(ssh -o ConnectTimeout=8 -o BatchMode=yes "$h" 'bash -s' < "$DIR/install-cloudflared.sh" 2>&1)
    if echo "$out" | grep -q 'does not permit you to SSH'; then
      out=$(ssh -o ConnectTimeout=8 -o BatchMode=yes "root@$h" 'bash -s' < "$DIR/install-cloudflared.sh" 2>&1)
    fi
    echo "$h :: $(echo "$out" | tail -2 | tr '\n' ' ')" >> "$LOG"
  ) &
done
wait
echo "DONE" >> "$LOG"
