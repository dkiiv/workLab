# Work Environment Inventory (TEMPLATE — fill in)

**IP / host → name → role map for the work environment.** Quick reference for
everything the agent touches, with the doc where each thing's full story lives.

**Last updated:** YYYY-MM-DD

> Delete this block when the first real data lands. Keep the "Last updated"
> line honest, and stamp a section `**verified YYYY-MM-DD**` when it was checked
> against the live systems — the stamp is the timestamp agents trust.

## Topology

```text
(corporate network)
 │
 ├── host-name        10.0.0.x   role, owner, OS          → docs/that-host.md
 ├── vm / lxc / wsl   ...
 └── cloud            account/region — what lives there, access path
```

## Hosts

| Host | Address | Role | Key services | Owning doc |
|---|---|---|---|---|
| SET-ME | — | — | — | — |

## Reachability planes

Every way a host can be reached (corporate LAN, VPN, overlay network, jump host,
cloud console). Audits that test only one plane miss the paths people actually use.

| Host | Plane | Address | Notes |
|---|---|---|---|
| SET-ME | — | — | — |

## Ingress map (external → internal)

Every entry point from outside, and WHY it uses that path (tunnel vs reverse proxy vs
port forward vs static hosting). The "why" is what stops the next person from
"simplifying" it into something that breaks.

| Endpoint | Served by | Path to origin | Auth | Why this path |
|---|---|---|---|---|
| SET-ME | — | — | — | — |

## Accounts & access paths

How the agent authenticates where it's allowed to (tool names, env var NAMES —
never values, never personal MFA/credentials):

Key-based host access is declared in one place (see `docs/access-as-code.md`); this
table only points at it.

| System | Access method | Notes |
|---|---|---|
| SET-ME | — | — |

## Endpoints / URLs

| URL / endpoint | What it fronts | Host | Auth |
|---|---|---|---|
| SET-ME | — | — | — |

## Standing schedules

Cron jobs, timers, sync jobs, CI pipelines that run without anyone:

| What | Where | When | Doc |
|---|---|---|---|
| SET-ME | — | — | — |
