# HANDOFF — Pithos

**State as of 2026-12-09.** The web UI is at v0.9.2 (2026-10-07) and runs on the maintainer's Proxmox hosts, which see each other in the mesh view. The MCP server `pithos-mcp` 0.1.0 is packaged and works locally.

> Install and usage for people running Pithos themselves: see `docs/handoff.md`. This file is the maintainer's current state.

## What works

- Clone LXC and VM templates onto the tailnet with one click: template choice, bridge selection (public bridges are refused unless explicitly allowed), start at boot on by default.
- Windows VM recipe (the recipe ships, not the image), SMART disk health, the transfer between hosts, the mesh view across hosts with per-peer credentials.
- Golden LXC template 9000 rebuilt 2026-12-09: Debian 13.8, Tailscale 1.106.4, cloudflared 2026.12.0.

## Changed today (2026-12-09)

- `pithos-mcp`: a provision now counts as successful only when the web UI's final `[OK] All done.` line arrives. Before, any `[!]` line meant failure, so an intentional no-start-at-boot provision reported `success:false`. Tests are in `mcp/tests/test_success.py`.

## Open

- **Publish `pithos-mcp` to PyPI and the MCP registry.** Pending: a brand-new project name needs a PyPI pending publisher, which is not set up yet.
- **Four untracked cloudflared scripts in `scripts/`:** `build-template-cloudflared.sh`, `distribute-lxc-template.sh`, `fleet-install-cloudflared.sh` and `install-cloudflared.sh`. They were used for the template refresh. Commit them or delete them.

## Where to look

- `docs/handoff.md`: install and first steps (user-facing).
- `docs/DESIGN.md` → `docs/architecture.md`.
- `docs/OPERATIONS.md` → `docs/troubleshooting.md`.
- `docs/SECURITY.md`, `docs/mcp.md`.
- `docs/CHANGELOG.md`: an index of the per-version release notes.
