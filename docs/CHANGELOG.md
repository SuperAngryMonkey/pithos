# Changelog — Pithos

Per-version detail lives in the `vX.Y.Z-release-notes.md` files in this folder. This is the index, newest first.

## Unreleased
- **mcp:** provision success now means the web UI's final `[OK] All done.` line arrived. A start-at-boot warning no longer reports `success:false` (2026-12-09).
- **Docs:** HANDOFF, DESIGN, OPERATIONS, CHANGELOG and CLAUDE.md to meet the fleet standard (2026-12-09).

## mcp 0.1.0 — 2026-10-07
- `pithos-mcp` packaged for PyPI and the MCP registry (not yet published).

## v0.9.2 — 2026-10-07
- Fixes: the transfer VMID probe, and `qm` overrides for VM clones. See [v0.9.2-release-notes.md](v0.9.2-release-notes.md).
- 2026-09-27: `PITHOS_DEMO` mode serves placeholder data for screenshots.

## v0.9.1 / v0.9.0 — 2026-09-07
- One-command install (`bootstrap.sh`), Advanced and Help tabs, and a handoff guide.
- Windows 11 sysprep: handles Reserved Storage.

## v0.8.1 / v0.8.0 — 2026-09-07
- Light theme matching Clio.
- Ships the Windows recipe instead of the image; safe defaults for public use.

## v0.7.x — 2026-09-07
- Mesh view; per-peer mesh credentials; docs for other tailnets. See [v0.7.0](v0.7.0-release-notes.md).

## v0.6.0 — 2026-09-07
- Network bridge selection. See [v0.6.0](v0.6.0-release-notes.md).

## v0.5.0 — 2026-09-07
- VM provisioning. See [v0.5.0](v0.5.0-release-notes.md).

## v0.4.0 — 2026-09-05
- Template choice. See [v0.4.0](v0.4.0-release-notes.md).

## v0.3.1 — 2026-08-26
- Start at boot set explicitly on provisioning and surfaced in the UI and API. See [v0.3.1](v0.3.1-release-notes.md).

## v0.3.0 — 2026-08-23
- Renamed Tupperware → Pithos. See [rename.md](rename.md).

## v0.2.x — 2026-08
- Transfer between hosts, SMART disk health (v0.2.8), and more. See the `v0.2.*-release-notes.md` files and [v0.2-design.md](v0.2-design.md).

## v0.1.x
- First releases as Tupperware. See the `v0.1.*-release-notes.md` files.
