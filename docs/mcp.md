# Pithos MCP - design

`mcp/` ships `pithos-mcp`, a Model Context Protocol server that lets an AI
client (Claude Desktop, Claude Code, or any MCP client) read Pithos hosts and
provision on them without the browser or a shell. Setup lives in
[`mcp/README.md`](../mcp/README.md), which is also the PyPI page. This file is
the why.

## Shape

A stdio server that is a **thin HTTP client** over the Pithos web app on each
host. It runs no `pct`, `qm` or SSH. Every action is a call to an endpoint the
browser UI already uses, so the server has no more reach than someone signed in
to the web UI - and much less code in which to get that wrong.

```
┌──────────────┐  stdio   ┌──────────────┐  HTTP + Basic auth   ┌────────────────────┐
│  AI client   │ ───────→ │  pithos-mcp  │ ───────────────────→ │ Pithos on host A   │
│              │  (MCP)   │  (no root)   │ ──────────┐          │ /api/*, /clone-... │
└──────────────┘          └──────────────┘           │          └─────────┬──────────┘
                                                     └──→ host B, C ...   ▼
                                                                 pct/qm clone → tailnet join
```

## Tools

| Tool | Kind | Endpoint |
|---|---|---|
| `pithos_list_hosts` | read | local config only |
| `pithos_host_status` | read | `GET /api/status` |
| `pithos_list_containers` | read | `GET /api/containers` |
| `pithos_list_templates` | read | `GET /api/templates` |
| `pithos_list_bridges` | read | `GET /api/bridges` |
| `pithos_mesh` | read | `GET /api/mesh` |
| `pithos_disk_health` | read | `GET /api/disks` |
| `pithos_provision` | write | `POST /clone-stream` |

There is no destroy, stop or transfer tool. Removing a guest, or moving one
between hosts, stays a human action in the web UI or the Proxmox UI. Every tool
except `pithos_provision` carries `readOnlyHint`, so clients that honour MCP
annotations can auto-approve reads and still ask before a write.

## `pithos_provision` safety

- **Dry-run by default.** The first call resolves the whole plan - host, VMID,
  template, bridge, storage, sizing - against the host's live lists and
  returns it without creating anything. Creating takes a second call with
  `dry_run=false`, so in a client that asks before each call a real provision
  is two deliberate approvals.
- **Validated before the plan is shown.** An unknown template or bridge, a disk
  size on a VM template, or a malformed hostname fails during the dry run,
  not halfway through a clone.
- **Private bridge unless told otherwise.** With no `bridge`, the server picks
  the host's first private bridge that has an address - the same instinct as
  the web UI, minus address-less bridges that rarely have DHCP. A bridge the
  host flags public is refused unless `allow_public_bridge=true`, and the plan
  marks it `PUBLIC`. This exists because one host's templates were bound to its
  public /29: inheriting the template's bridge would have put new guests on
  the internet.
- **Start at boot by default**, matching the web UI since v0.3.1.

## Several hosts

`PITHOS_HOSTS=name=url,...` names each host; every tool takes `host=` and the
first entry is the default. A host that keeps its own credential - typically
an internet-facing node - carries it in its URL (`http://user:pass@host:8081`).
Everything else uses `PITHOS_USER` / `PITHOS_PASS`. That is the same
convention as the web app's own `PITHOS_PEERS`, so one mental model covers
both.

The client does not discover hosts from a host's mesh view. Each host it may
provision on is listed explicitly where the client is configured, so adding a
peer to someone's mesh never silently widens what an AI client can write to.
`pithos_mesh` is read-only.

## Credentials

- Credentials are parsed out of URLs at startup and never returned by any
  tool, echoed in an error, or logged. `pithos_list_hosts` reports only
  whether a host is authenticated.
- The credential is the web app's admin credential; the app has no read-only
  role yet, so a read-only client is not possible. Treat the client config as
  holding an admin password, because it does.
- The installer (v0.9.0+) generates a credential on every new host. A host
  installed with `PITHOS_NO_AUTH=1` answers without one.

## Versioning

The client is versioned and released separately from the host app: host
releases are tagged `vX.Y.Z`, client releases `mcp-vX.Y.Z`, and only the
latter trigger `.github/workflows/publish-mcp.yml` (PyPI Trusted Publishing).
The client depends only on the documented `/api/*` JSON shapes and the
`/clone-stream` form fields, so it works against any host from v0.6.0
(bridge selection) onward. Against older hosts the template and bridge lists
are missing and provisioning falls back to errors, not guesses.

## Checking it

```bash
pithos-mcp --check       # validates config, contacts every host, exits 0/1/2
python -m unittest discover -s mcp/tests
```

`--check` exits 2 on a configuration error and 1 if any host is unreachable or
rejects its credential.
