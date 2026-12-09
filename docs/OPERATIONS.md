# OPERATIONS — Pithos

Detailed fixes are in **[troubleshooting.md](troubleshooting.md)**. Install is in **[handoff.md](handoff.md)**.

## Locations

One Pithos per Proxmox host, joined into a mesh via `PITHOS_PEERS`. On each host:
- `/opt/pithos/app.py`: the web UI.
- `/usr/local/sbin/pithos-*`: the scripts.
- `pithos.service`: the systemd unit.

## Install and update

```bash
curl -fsSL https://raw.githubusercontent.com/SuperAngryMonkey/pithos/main/bootstrap.sh | bash
```

Re-running it updates in place and keeps the admin credential. The initial password is in `/root/.pithos/initial-password`.

## Routine

```bash
systemctl status pithos
journalctl -u pithos -f
pithos-preflight            # checks host prerequisites
```

**Do not run `systemctl cat pithos.service` in a shared session.** The unit's environment carries the mesh peer credentials.

## Template refresh (golden LXC 9000)

1. Clone 9000 to a scratch VMID.
2. Upgrade it and clean it (remove machine-id, SSH host keys and the Tailscale state).
3. `vzdump` it, then `pct restore --force` onto 9000.
4. Run `pct template 9000`.
5. Distribute to the other hosts (`scripts/distribute-lxc-template.sh`).

Back up the old 9000 first. It was last refreshed on 2026-12-09.

## MCP

`pithos-mcp --check` validates the config and reaches every host. See [mcp.md](mcp.md).
