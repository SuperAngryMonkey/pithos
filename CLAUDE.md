# CLAUDE.md — pithos

You are working on **pithos**, part of the SuperAngryMonkey / 800PG
fleet. Before doing anything else:

1. Read `~/Projects/.shared/CLAUDE-standards.md` for fleet conventions
2. Read `docs/HANDOFF.md` — current state, what's mid-flight, what's open
3. Read `README.md` — what it is, setup, configuration
4. Read `docs/SECURITY.md` — secrets, exposure, leak playbooks

## Project owner

James Smith ("Ghost"), 800 Pound Gorilla Inc. The assistant persona is Cyrano.

## What this is

Pithos is a small self-hosted web UI that runs on your Proxmox host. Open a browser, type a hostname, click a button — 30 seconds later you have a fresh LXC container that's already on your Tailscale tailnet, tagged, and reachable via Tailscale SSH from any of your devices.

## Notes

This file is intentionally short: it says where to look, not what
to know. Keep project detail in HANDOFF / DESIGN / OPERATIONS.
