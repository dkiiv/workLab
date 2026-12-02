---
name: docs-live-sync
description: "Use when verifying or refreshing repo docs against live systems."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [docs, audit, drift, inventory, secrets, runbooks]
    related_skills: [work-shared-skills]
---

# Keep the repo's docs true to the live environment

Convention (see `docs/README.md`): root `README.md` = index, `docs/<topic>.md` = one doc
per system/tool/incident, `files/<tool>/` = the scripts/config a doc references, with
its own README; secrets live in gitignored `*.env` files and only their PATHS are written.

Docs rot fast — hardware changes, configs grow, "design" docs become "implemented",
services get retired while their docs live on. NEVER trust a doc's claims; verify them
against the live system, then rewrite with a `**verified YYYY-MM-DD**` stamp.

## When to use

- "Make sure doc X is up to date", "is everything in the repo accurate?", or pushing
  infrastructure doc updates.
- Before/after a hardware or config change on any documented system.
- Retiring or renaming a service (see "Three sweeps" — a doc edit alone is never enough).

## Single-doc workflow

1. **Read the repo state first.** `git status --short` (an untracked `files/<tool>/` =
   a tool was built but never committed), `git log --oneline -5`, the root index, the
   target doc. List what the doc *claims*.
2. **Verify each claim on the live system** (read-only probes):
   - Host/network docs: addresses, routes, resolver, which daemon owns each interface,
     `systemctl is-enabled`, the DMI product name (never guess hardware), config files
     verbatim, boot history for reboot claims.
   - Tool docs: `ls` the deployed dir, diff deployed files vs `files/<tool>/`, read the
     deployed entrypoint's real flags, check results/logs for "has it ever run?".
   - Service docs: the live process command line (`ss -ltnp` → `/proc/<pid>/cmdline`) is
     ground truth, not the config comment or the doc.
3. **Rewrite to match reality**: status lines, live config blocks verbatim, dated facts,
   real numbers, a "known gaps / next steps" section, incidents as dated sections.
4. **Commit hygiene** (below), then commit with a message saying what was verified and when.
5. **Sync fixes back to the deployed copy.** A script fixed in the repo but not copied to
   its deploy location is half-done.

## Full-repo audit variant

1. Enumerate claims cheaply: one `grep -rn` over `README.md docs/` for version stamps,
   ports and hostnames; read the inventory doc as the claim backbone.
2. Probe all hosts in parallel from ONE call (a dict `host → probe script`, a thread
   pool over `ssh -o ConnectTimeout=6 -o BatchMode=yes`). Use resolvable addresses or real
   ssh-config aliases. Per host: hostname, OS release, `systemctl is-active <units>`,
   listening ports, documented dirs, accelerators where claimed.
3. Cover access gaps: hosts without key access → the platform's exec path (hypervisor
   container exec, cluster exec). Deeply nested quoting through ssh→sudo→exec breaks —
   write the probe to a file and pipe `bash -s < probe.sh`. Hypervisor inventories need
   containers AND VMs (VMs rot out of docs first).
4. Public endpoints: loop DNS + `curl -o /dev/null -w "%{http_code}"` over every documented
   hostname — one sweep confirms DNS, auth gating (302 vs 200) and retired names (NXDOMAIN).
5. Classify each finding: doc wrong → fix the doc; system missing/dead → mark the doc with a
   dated status ("not deployed as of …", "OFFLINE — last seen …") rather than deleting it;
   environment-side cleanup the repo can't do → open item.
6. Report three lists: verified-accurate (coverage), drift fixed, open environment items.

## Retiring or renaming a service = three sweeps

- **Repo sweep**: grep port, alias, old name across `README.md docs/ files/` and fix EVERY
  hit — the same fact is usually duplicated in several docs and in a summary block at the
  BOTTOM of a doc. `git rm` the doc + `files/<tool>/`, re-grep with a BROADER pattern until
  zero. Find CONSUMERS (other docs pointing at that port/hostname) and flag them rather than
  silently rewriting their configs. Verify a replacement is up before writing "X is the only
  server".
- **Live host sweep**: delete the app's artifacts (data dirs, venvs, launchers). Before
  deleting an app root, check for user output worth keeping. Afterwards confirm sibling
  services survived and show reclaimed space.
- **Public-endpoint sweep**: remove the ingress rule, restart the connector, verify the
  surviving hostnames still answer; DNS records / access-policy apps on the provider side are
  a separate step (often needs the owner's dashboard).
Update the agent's own copies in the same session (memory topology, config aliases, skill
host tables) — docs, memory and config must land on one topology.

## Commit hygiene

- Untracked tool code → add the whole `files/<tool>/` tree + a short README (quick start,
  layout table, hard rules).
- Secret-scan the staged diff: `git diff --cached | grep -inE 'password|passwd|token|secret'`.
  Only lines starting with `+` are new; pre-existing exposure in context lines gets reported,
  not silently scrubbed (rotation/history rewrite is the owner's call).
- **A grep over tool output is NOT a secret scan** — tool results may mask secret-looking
  strings as `***`, so the file on disk can hold a live secret while your grep reads clean.
  Verify byte-wise in Python against the actual secret source, printing only booleans:
  `live=open(secpath).read().strip(); [f for f in tracked if live in open(f, errors='ignore').read()]`.
  Same for history (loop `git log --all` blobs). Never paste the secret into a replacement
  command; regex it in place, then re-verify membership is False.
- The root index goes stale when a doc lands — update it in the same commit.

## Pitfalls

- **Guessed ownership is wrong half the time** (which daemon owns an interface, which unit
  owns a port). Ask the system: profile names, route metrics, resolver status, unit files.
- **"Not yet implemented" is stale in both directions** — the tool may be deployed and have
  run data. Check run/results dirs before writing status.
- **Config comments lie**: a "production setup" comment may not match the live values.
  Quote the live command line.
- **Hardware/version claims carry forward silently** — re-pull device counts, adapters, OS
  and tool versions; the doc's own "Last updated" is not evidence.
- **Timer-activated jobs read as dead** between runs (`service` inactive by design) — check
  the timer and its last journal lines before declaring a monitor down.
- **Offline ≠ broken**: an unreachable overlay-network node marked "last seen Nd ago" is
  powered off — mark the doc offline, don't troubleshoot the network.
- **A retired service's port gets reused** — grep for OTHER consumers of that port and fix
  their docs in the same commit.
- **A doc's reason can be wrong even when its state was right.** Treat "X is off because Y"
  as a hypothesis and re-test it before repeating it as a rule or using it to delete things.
- **A user asserting a fact about a live system is not evidence** — one probe settles it,
  and sometimes the doc is the stale side.
- **Historical blocks are exempt from sweeps**: blocks clearly labelled historical/rollback
  keep old values; only the live section must match reality.
