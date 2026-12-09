#!/usr/bin/env python3
"""Pithos MCP - provision Tailscale-joined containers and VMs on Proxmox.

A thin stdio MCP client over the Pithos web app that runs on each Proxmox
host. It never runs pct, qm or ssh itself: every action is an HTTP call to the
same endpoints the web UI uses, so this process holds no root power of its own.
There is no tool that removes anything.

One host:
  PITHOS_URL                 http://<host>:8080
  PITHOS_USER / PITHOS_PASS  the web app's admin credential

Several hosts:
  PITHOS_HOSTS  name=url[,name=url...]   - the first entry is the default host.
                A URL may carry its own credential (http://user:pass@host:8081)
                for a host that does not share PITHOS_USER / PITHOS_PASS.

Optional:
  PITHOS_TIMEOUT       provisioning timeout in seconds (default 600)
  PITHOS_READ_TIMEOUT  read-call timeout in seconds (default 45)

The pre-0.3.0 TUPPERWARE_* names are still read as a fallback.
"""
from __future__ import annotations

import argparse
import asyncio
import functools
import os
import re
import sys
from typing import Optional
from urllib.parse import unquote, urlsplit, urlunsplit

import logging

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

__version__ = "0.1.0"

NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
HOSTNAME_RE = re.compile(r"^[a-zA-Z0-9-]+$")
STORAGE_RE = re.compile(r"^[a-zA-Z0-9_-]+$")


class ConfigError(Exception):
    """Bad PITHOS_* configuration. Messages never include credentials."""


class ToolError(Exception):
    """A failure reported back to the client as {"error": ...}."""


def _getenv(env, name: str, default: str = "") -> str:
    return env.get("PITHOS_" + name, env.get("TUPPERWARE_" + name, default))


def _split_url(url: str, label: str):
    """Return (base_url_without_credentials, (user, pass) or None)."""
    p = urlsplit(url.strip())
    try:
        port = p.port
    except ValueError:
        raise ConfigError(f"{label}: invalid port")
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ConfigError(f"{label}: expected an http(s) URL such as http://host:8080")
    auth = (unquote(p.username), unquote(p.password or "")) if p.username else None
    host = f"[{p.hostname}]" if ":" in p.hostname else p.hostname
    netloc = host + (f":{port}" if port else "")
    return urlunsplit((p.scheme, netloc, p.path.rstrip("/"), "", "")), auth


def load_hosts(env=None) -> dict:
    """Parse the environment into {name: {"url": str, "auth": tuple|None}}.

    Insertion order is preserved; the first host is the default.
    """
    env = os.environ if env is None else env
    user = _getenv(env, "USER")
    default_auth = (user, _getenv(env, "PASS")) if user else None
    hosts: dict = {}

    raw = _getenv(env, "HOSTS").strip()
    if raw:
        for i, item in enumerate(raw.split(","), 1):
            item = item.strip()
            if not item:
                continue
            name, sep, url = item.partition("=")
            name = name.strip()
            if not sep or not url.strip() or not NAME_RE.match(name):
                raise ConfigError(
                    f"PITHOS_HOSTS entry {i} must look like name=http://host:8080")
            if name in hosts:
                raise ConfigError(f"PITHOS_HOSTS: host name {name!r} is used twice")
            base, auth = _split_url(url, f"PITHOS_HOSTS entry {name!r}")
            hosts[name] = {"url": base, "auth": auth or default_auth}
        if hosts:
            return hosts

    single = _getenv(env, "URL").strip()
    if single:
        base, auth = _split_url(single, "PITHOS_URL")
        return {"default": {"url": base, "auth": auth or default_auth}}

    raise ConfigError(
        "No Pithos host configured. Set PITHOS_URL=http://<host>:8080 "
        "(plus PITHOS_USER / PITHOS_PASS), or PITHOS_HOSTS=name=url,...")


PROVISION_TIMEOUT = float(_getenv(os.environ, "TIMEOUT", "600"))
READ_TIMEOUT = float(_getenv(os.environ, "READ_TIMEOUT", "45"))

_HOSTS: Optional[dict] = None


def _hosts() -> dict:
    global _HOSTS
    if _HOSTS is None:
        try:
            _HOSTS = load_hosts()
        except ConfigError as e:
            raise ToolError(str(e))
    return _HOSTS


def _resolve(host: Optional[str]):
    hosts = _hosts()
    if not host:
        name = next(iter(hosts))
        return name, hosts[name]
    if host not in hosts:
        raise ToolError(f"Unknown host {host!r}. Configured: {', '.join(hosts)}")
    return host, hosts[host]


def _http_error(name: str, e: Exception) -> ToolError:
    if isinstance(e, httpx.HTTPStatusError):
        code = e.response.status_code
        if code == 401:
            return ToolError(f"{name}: authentication failed - check this host's credential")
        if code == 403:
            return ToolError(f"{name}: refused (403) - this machine's address is not "
                             "in the host's PITHOS_ALLOW_SOURCES")
        return ToolError(f"{name}: HTTP {code}")
    return ToolError(f"{name}: could not reach Pithos ({type(e).__name__}: {e})")


async def _get(host: Optional[str], path: str) -> tuple:
    name, h = _resolve(host)
    try:
        async with httpx.AsyncClient(timeout=READ_TIMEOUT, auth=h["auth"]) as client:
            r = await client.get(h["url"] + path)
            r.raise_for_status()
            return name, r.json()
    except Exception as e:
        raise _http_error(name, e)


def _safe(fn):
    """Turn ToolError into a structured {"error": ...} result."""
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        try:
            return await fn(*args, **kwargs)
        except ToolError as e:
            return {"error": str(e)}
    return wrapper


# httpx logs every request URL at INFO; keep stderr quiet in client logs.
logging.getLogger("httpx").setLevel(logging.WARNING)

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

mcp = FastMCP("pithos")


@mcp.tool(annotations=READ)
@_safe
async def pithos_list_hosts() -> dict:
    """List the Pithos hosts this server is configured for. The first is the
    default used when a tool is called without host=. Credentials are never
    returned."""
    hosts = _hosts()
    return {
        "default": next(iter(hosts)),
        "hosts": [{"name": n, "url": h["url"], "authenticated": bool(h["auth"])}
                  for n, h in hosts.items()],
    }


@mcp.tool(annotations=READ)
@_safe
async def pithos_host_status(host: Optional[str] = None) -> dict:
    """Status of one Proxmox host: container and VM counts, CPU, memory and
    storage headroom, tailnet peers, the next free VMID (what a clone would get),
    storage backends, and whether the default template is ready. Call before
    provisioning."""
    name, data = await _get(host, "/api/status")
    return {"host": name, **data}


@mcp.tool(annotations=READ)
@_safe
async def pithos_list_containers(host: Optional[str] = None) -> dict:
    """Inventory of the LXC containers on a host: VMID, hostname, status,
    sizing, storage, LAN and tailnet IPs, start-at-boot, notes. Templates are
    excluded."""
    name, data = await _get(host, "/api/containers")
    return {"host": name, **data}


@mcp.tool(annotations=READ)
@_safe
async def pithos_list_templates(host: Optional[str] = None) -> dict:
    """Templates a host can clone from, with kind ("lxc" or "vm"), name, OS and
    VMID. Pass the VMID as template= to pithos_provision."""
    name, data = await _get(host, "/api/templates")
    return {"host": name, **data}


@mcp.tool(annotations=READ)
@_safe
async def pithos_list_bridges(host: Optional[str] = None) -> dict:
    """Network bridges on a host with their address and a public flag. A guest
    on a public bridge is on the internet."""
    name, data = await _get(host, "/api/bridges")
    return {"host": name, **data}


@mcp.tool(annotations=READ)
@_safe
async def pithos_mesh(host: Optional[str] = None) -> dict:
    """The mesh as one host sees it: that host plus every peer in its
    PITHOS_PEERS, each with resources and reachability. Peers are contacted
    over the tailnet only."""
    name, data = await _get(host, "/api/mesh")
    return {"host": name, **data}


@mcp.tool(annotations=READ)
@_safe
async def pithos_disk_health(host: Optional[str] = None) -> dict:
    """SMART health for a host's physical disks: model, capacity, power-on
    hours, wear, lifetime writes, reallocated sectors, temperature and the
    drive's PASS/FAIL verdict. NVMe reports used_pct directly; for SATA drives
    without a trustworthy life-left attribute used_pct is null and
    drive_writes (full-capacity writes) is the wear signal."""
    name, data = await _get(host, "/api/disks")
    return {"host": name, **data}


@mcp.tool(annotations=ToolAnnotations(
    readOnlyHint=False, destructiveHint=False, idempotentHint=False,
    openWorldHint=False))
@_safe
async def pithos_provision(
    hostname: str,
    host: Optional[str] = None,
    template: Optional[str] = None,
    bridge: Optional[str] = None,
    storage: Optional[str] = None,
    vmid: Optional[int] = None,
    cores: Optional[int] = None,
    memory: Optional[int] = None,
    disk: Optional[int] = None,
    start_at_boot: bool = True,
    allow_public_bridge: bool = False,
    dry_run: bool = True,
) -> dict:
    """Clone a template into a new guest that joins the tailnet by itself.

    SAFETY: dry_run defaults to True and returns the resolved plan without
    creating anything. To create, call again with the same arguments and
    dry_run=False. Nothing in this server removes a guest.

    Args:
      hostname:  Guest hostname (letters, digits, hyphens). Also its tailnet name.
      host:      Which configured Pithos host. Omit for the default.
      template:  Template VMID from pithos_list_templates. Omit for the host's
                 default template. VM templates (Windows) take several minutes
                 and restart once at the end to apply the hostname.
      bridge:    Network bridge from pithos_list_bridges. Omit to use the
                 host's first private bridge that has an address.
      storage:   Storage backend. Omit for the host default.
      vmid:      Explicit VMID (>= 100). Omit to take the next free one.
      cores:     CPU cores (omit for the template's value).
      memory:    RAM in MB (omit for the template's value).
      disk:      Root disk in GB, grow-only. Containers only.
      start_at_boot: Start the guest when the host boots. Default True.
      allow_public_bridge: Required to place a guest on a bridge flagged public.
      dry_run:   True (default) = plan only. False = create it.
    """
    hostname = (hostname or "").strip()
    if not HOSTNAME_RE.match(hostname):
        raise ToolError("Invalid hostname: letters, digits and hyphens only.")
    if storage is not None and not STORAGE_RE.match(storage):
        raise ToolError(f"Invalid storage name: {storage!r}")
    if vmid is not None and (not isinstance(vmid, int) or vmid < 100):
        raise ToolError("vmid must be an integer >= 100.")
    for label, val in (("cores", cores), ("memory", memory), ("disk", disk)):
        if val is not None and (not isinstance(val, int) or val <= 0):
            raise ToolError(f"{label} must be a positive integer.")

    (name, status), (_, tpl), (_, br) = await asyncio.gather(
        _get(host, "/api/status"), _get(host, "/api/templates"),
        _get(host, "/api/bridges"))

    templates = {str(t["vmid"]): t for t in tpl.get("templates", [])}
    if template is not None:
        template = str(template).strip()
        if template not in templates:
            raise ToolError(f"{name}: no template {template}. "
                            f"Available: {', '.join(templates) or 'none'}")
        chosen = templates[template]
    else:
        if not status.get("template_ready", True):
            raise ToolError(f"{name}: the default template is not built yet "
                            "(run pithos-build-template on the host).")
        lxc = [t for t in templates.values() if t.get("kind") == "lxc"]
        chosen = lxc[0] if len(lxc) == 1 else None
    kind = chosen.get("kind") if chosen else "lxc"
    if kind == "vm" and disk is not None:
        raise ToolError("disk resizing is supported for containers only; "
                        "resize a VM's disk in Proxmox after it is created.")

    bridges = {b["name"]: b for b in br.get("bridges", [])}
    if bridge is not None:
        if bridge not in bridges:
            raise ToolError(f"{name}: no bridge {bridge!r}. "
                            f"Available: {', '.join(bridges) or 'none'}")
    else:
        private = [b for b in bridges.values() if not b.get("public")]
        # A private bridge with an address beats one with none: an address-less
        # bridge is usually an unused or internal-only switch with no DHCP.
        private.sort(key=lambda b: not b.get("cidr"))
        if not private:
            raise ToolError(f"{name}: no private bridge found; pass bridge= "
                            "explicitly (and allow_public_bridge=True if public).")
        bridge = private[0]["name"]
    public = bool(bridges[bridge].get("public"))
    if public and not allow_public_bridge:
        raise ToolError(f"{name}: bridge {bridge} is PUBLIC ({bridges[bridge].get('cidr')}). "
                        "A guest there is on the internet. Pass "
                        "allow_public_bridge=True only if that is intended.")

    plan = {
        "host": name,
        "hostname": hostname,
        "vmid": vmid if vmid is not None else status.get("next_vmid"),
        "template": (f"{chosen['vmid']} {chosen.get('name', '')} ({kind})"
                     if chosen else "host default"),
        "bridge": f"{bridge} {bridges[bridge].get('cidr', '')}".strip()
                  + (" PUBLIC" if public else ""),
        "storage": storage or status.get("default_storage"),
        "cores": cores if cores is not None else "template value",
        "memory_mb": memory if memory is not None else "template value",
        "disk_gb": disk if disk is not None else "template value",
        "start_at_boot": start_at_boot,
    }

    if dry_run:
        return {"dry_run": True, "plan": plan,
                "next_step": "Call pithos_provision again with the same "
                             "arguments plus dry_run=False to create it."}

    form = {"hostname": hostname, "bridge": bridge}
    if start_at_boot:
        form["onboot"] = "1"
    for key, val in (("template", template), ("vmid", vmid), ("cores", cores),
                     ("memory", memory), ("disk", disk), ("storage", storage)):
        if val is not None:
            form[key] = str(val)

    _, h = _resolve(name)
    lines: list = []
    try:
        async with httpx.AsyncClient(timeout=PROVISION_TIMEOUT, auth=h["auth"]) as client:
            async with client.stream("POST", h["url"] + "/clone-stream", data=form) as r:
                r.raise_for_status()
                async for line in r.aiter_lines():
                    if line:
                        lines.append(line)
    except Exception as e:
        return {"error": f"Provisioning request failed: {_http_error(name, e)}",
                "plan": plan, "console": "\n".join(lines)}

    return {"dry_run": False, "success": _provision_succeeded(lines),
            "plan": plan, "console": "\n".join(lines)}


def _provision_succeeded(lines: list) -> bool:
    """True when the web UI's clone stream reached its final success line.

    /clone-stream prints "[OK] All done." only after the clone script exited 0
    and the overrides ran; every failure path returns before it. Lines that
    start with "[!]" are not all failures: the clone script prints
    "[!] onboot DISABLED ..." as a warning when start_at_boot=False, which used
    to make an intentional no-boot provision report success:false.
    """
    return any("[OK] All done." in ln for ln in lines)


async def _check() -> int:
    """Validate config and reach every host. Used by `pithos-mcp --check`."""
    try:
        hosts = _hosts()
    except ToolError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2
    rc = 0
    for n in hosts:
        try:
            _, s = await _get(n, "/api/status")
            print(f"ok    {n:<12} {s.get('hostname')}: {s.get('ct_count')} CTs, "
                  f"{s.get('vm_count')} VMs, next VMID {s.get('next_vmid')}")
        except ToolError as e:
            print(f"FAIL  {n:<12} {e}")
            rc = 1
    return rc


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        prog="pithos-mcp",
        description="stdio MCP server for Pithos (Proxmox provisioning).")
    parser.add_argument("--version", action="version",
                        version=f"pithos-mcp {__version__}")
    parser.add_argument("--check", action="store_true",
                        help="validate configuration, contact every host, and exit")
    args = parser.parse_args(argv)
    if args.check:
        sys.exit(asyncio.run(_check()))
    try:
        _hosts()
    except ToolError as e:
        sys.exit(f"pithos-mcp: {e}")
    mcp.run()


if __name__ == "__main__":
    main()
