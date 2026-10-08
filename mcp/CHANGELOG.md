# pithos-mcp changelog

The MCP client is versioned separately from the Pithos host app. Host app
releases are tagged `vX.Y.Z`; MCP releases are tagged `mcp-vX.Y.Z`.

## 0.1.0 - first published release

- Installable from PyPI as `pithos-mcp` (console script `pithos-mcp`).
- Several hosts: `PITHOS_HOSTS=name=url,...`, each URL optionally carrying its
  own `user:pass@` credential. `PITHOS_URL` still works for one host. Every
  tool takes an optional `host=`.
- New tools: `pithos_list_hosts`, `pithos_list_templates`,
  `pithos_list_bridges`, `pithos_mesh`.
- `pithos_provision` gains `template`, `bridge`, `start_at_boot` and
  `allow_public_bridge`. With no bridge given it picks the host's first private
  bridge, as the web UI does, and it refuses a bridge flagged public unless
  `allow_public_bridge=True`. Template and bridge are validated during the dry
  run, against the host's real lists.
- `pithos-mcp --check` validates configuration and contacts every host.
- Configuration errors no longer stop the process at import, and never echo
  credentials.
- Tool annotations: every tool except `pithos_provision` is marked read-only.
- `mcp` pinned below 2.0, which removed `mcp.server.fastmcp`.
