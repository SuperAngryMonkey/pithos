# DESIGN — Pithos

The full design is in **[architecture.md](architecture.md)**, with the v0.2 rationale in [v0.2-design.md](v0.2-design.md) and [v0.2-transfer.md](v0.2-transfer.md). This page lists the decisions that shape the tool.

## Goal

One click from a Proxmox host to a container (or VM) that is already on the tailnet, tagged and starting at boot. No Proxmox UI walk-through and no manual `tailscale up`.

## Decisions

- **Clones only what it is given.** Pithos clones templates. It does not replace the Proxmox UI and does not manage anything it did not create.
- **Runs on the host itself.** It is a single Flask `app.py` in `/opt/pithos` plus `/usr/local/sbin/pithos-*` scripts, so it can call `pct` and `qm` directly.
- **Short-lived auth keys.** The clone script mints a 10-minute tagged Tailscale key through OAuth for each clone. No long-lived key sits in a template.
- **Start at boot by default** (v0.3.1). A container that silently stays down after a power cut is almost never what anyone wants.
- **Public bridges refused by default** (v0.6.0). A clone inherits the template's bridge, which on a host with a public bridge would put it straight on the internet.
- **Ship the Windows recipe, not the image** (v0.8.0), for licensing reasons and safe public defaults.
- **Mesh with per-peer credentials** (v0.7.x). Each host lists its peers in `PITHOS_PEERS` and shows all hosts in one view.
- **MCP as a separate package** (`mcp/`). It talks to the web UI over HTTP with the same credentials and dry-runs before it creates anything.

## Intentionally not included

- Managing guests it did not create.
- A central server. Each host runs its own Pithos, and the mesh is peer-to-peer.
