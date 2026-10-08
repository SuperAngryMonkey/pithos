# pithos-mcp

<!-- mcp-name: io.github.SuperAngryMonkey/pithos -->

An MCP server for [Pithos](https://github.com/SuperAngryMonkey/pithos), the
small web app that clones Proxmox templates into containers and VMs that join
your Tailscale tailnet by themselves. Ask your AI client for a container; it
plans it, shows you the plan, and builds it when you say so.

- **Dry-run by default.** `pithos_provision` returns the resolved plan - host,
  VMID, template, bridge, storage, sizing - and creates nothing until it is
  called again with `dry_run=false`.
- **Nothing here removes a guest.** There is no destroy, stop or delete tool.
- **No root on your machine.** This server only makes HTTP calls to the Pithos
  web app on each host, using the same endpoints as the browser UI. It never
  runs `pct`, `qm` or `ssh`.
- **Public bridges need a yes.** Unless you name one, a guest goes on the
  host's first private bridge. A bridge Pithos flags public is refused unless
  you pass `allow_public_bridge=true`.
- **Several hosts.** Point it at one Proxmox host or a handful; every tool
  takes `host=`.

## What you need first

Pithos itself, running on at least one Proxmox VE host. As root on the host:

```bash
curl -fsSL https://raw.githubusercontent.com/SuperAngryMonkey/pithos/main/bootstrap.sh | bash
```

The installer prints the URL and an `admin` password (also saved to
`/root/.pithos/initial-password`). Those are the two things this server needs.
See the [main README](https://github.com/SuperAngryMonkey/pithos#readme) for
Tailscale OAuth and template setup.

The machine running this server must be able to reach the web app - usually
over the tailnet, at the host's `100.x` address or MagicDNS name.

## Install

```bash
uvx pithos-mcp --version        # or: pipx install pithos-mcp
```

## Configure

One host - Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "pithos": {
      "command": "uvx",
      "args": ["pithos-mcp"],
      "env": {
        "PITHOS_URL": "http://pve.your-tailnet.ts.net:8080",
        "PITHOS_USER": "admin",
        "PITHOS_PASS": "the password the installer printed"
      }
    }
  }
}
```

Claude Code:

```bash
claude mcp add pithos \
  --env PITHOS_URL=http://pve.your-tailnet.ts.net:8080 \
  --env PITHOS_USER=admin --env PITHOS_PASS=... \
  -- uvx pithos-mcp
```

Several hosts - replace `PITHOS_URL` with `PITHOS_HOSTS`. The first entry is
the default. A host with its own credential carries it in its URL; the others
use `PITHOS_USER` / `PITHOS_PASS`:

```
PITHOS_HOSTS=lab=http://pve1.your-tailnet.ts.net:8080,colo=http://admin:other-pass@100.64.0.9:8081
```

Percent-encode `@`, `:` or `,` inside a password (`%40`, `%3A`, `%2C`).

Check it before wiring it into a client:

```bash
PITHOS_URL=... PITHOS_USER=admin PITHOS_PASS=... uvx pithos-mcp --check
```

| Variable | Default | |
|---|---|---|
| `PITHOS_URL` | - | One host. Ignored when `PITHOS_HOSTS` is set. |
| `PITHOS_HOSTS` | - | `name=url,...` for several hosts. |
| `PITHOS_USER` / `PITHOS_PASS` | - | Credential for hosts whose URL does not carry one. |
| `PITHOS_TIMEOUT` | `600` | Seconds to wait for provisioning. Windows VMs take minutes. |
| `PITHOS_READ_TIMEOUT` | `45` | Seconds for read calls. |

## Tools

| Tool | | What it does |
|---|---|---|
| `pithos_list_hosts` | read | The hosts this server knows, and which is the default |
| `pithos_host_status` | read | Counts, CPU/memory/storage headroom, next free VMID, template readiness |
| `pithos_list_containers` | read | Containers on a host, with IPs and start-at-boot |
| `pithos_list_templates` | read | Templates to clone from, LXC and VM |
| `pithos_list_bridges` | read | Bridges, with their address and a public flag |
| `pithos_mesh` | read | A host's view of its peers (`PITHOS_PEERS`), over the tailnet only |
| `pithos_disk_health` | read | SMART health and wear for a host's disks |
| `pithos_provision` | write | Clone a template and join the tailnet. **Dry-run by default.** |

## A session

> **You:** Spin up a container called `lab-redis` with 2 cores and 2 GB.
>
> The client calls `pithos_provision` (dry run) and shows the plan: host `lab`,
> VMID 214, template `9000 tailscale-tmpl (lxc)`, bridge `vmbr0 192.168.1.10/24`,
> storage `local-zfs`, 2 cores, 2048 MB, start at boot.
>
> **You:** Go.
>
> The same call with `dry_run=false` streams the provisioning console back, and
> `lab-redis` is on your tailnet about thirty seconds later.

## Limits worth knowing

- The credential is the web app's admin credential. Anyone holding it can
  provision on that host through the browser too; treat it like one.
- The web app has no read-only role, so this server cannot be given a
  credential that only reads.
- VM templates accept `cores` and `memory`; resize a VM's disk in Proxmox.
- A Windows VM restarts once at the end of provisioning to take its hostname.
  That is expected.

## License

MIT, 800 Pound Gorilla Inc. Source and issues:
<https://github.com/SuperAngryMonkey/pithos>
