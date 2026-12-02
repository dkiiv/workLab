# Access as code — architecture outline

**Status:** outline, not built. Build it under `files/access/` (or adopt an existing
tool) and replace this line with the deployment record. `SET-ME` throughout.

**Problem:** agents and humans need SSH (or similar key-based) access to many hosts.
Hand-edited `authorized_keys` files drift, revocation is forgotten, and nobody can answer
"who can log into what". Fix: declare access in the repo, render it, deploy it, audit it.

## Model

```text
files/access/
  keys/authorized_keys     THE key file: every principal's PUBLIC key, one line each,
                           tagged <tool>:<group>/<name> in the comment
  hosts.yaml               the single authority: host → addr, user, role, enabled,
                           groups (which principal groups land here), aliases
  principals.md            human map of HOLDERS: principal → fingerprint → which machine
                           holds the private half (no private material, ever)
  scripts/<tool>.py        CLI: build / verify / audit / deploy / rollback / status /
                           check / add-principal / revoke-principal / keygen / who-can
  scripts/<tool>_lib.py    parsing + validation primitives (importable, unit-tested)
  scripts/collect.py       read-only harvest of live state → inventory/ (gitignored)
  bundles/                 GENERATED, gitignored: per-host authorized_keys + client_config
```

N principals × M hosts must never cost N×M tracked files: the matrix is expressed once
(`groups:` in `hosts.yaml`) and rendered on demand. Committed state = the key file +
`hosts.yaml`; everything deployable is re-rendered by `build`.

## Rules

1. **Private keys never enter the repo.** `verify` fails on any private-key block or
   private-key-shaped filename. Each private half lives only on the machine that owns it
   (agents: `~/.ssh/<tool>/<group>/<name>`); no escrow.
2. **Tagged lines are ours, untagged lines are foreign.** `deploy` replaces tagged lines
   wholesale and never touches untagged keys (other people's keys share these files).
3. **`deploy` is dry-run by default**, writes a timestamped `.bak` on the host first, and
   verifies by reading the file back (mismatch = "deployed?", never false success).
4. **Revocation = delete the line + deploy.** No host-side bookkeeping.
5. **Every agent is its own principal** (`agents/<host-role>`); humans are
   `admins/<name>`. Grants change only through the tool, never by hand on a box.
6. After any change: `build` → `verify` (must pass) → `audit` → commit → `deploy --apply`.

## Two trust directions — keep them apart

- **Inbound ACL** (`authorized_keys`, server side): owned by this tool.
- **Outbound trust** (`known_hosts`, client side): each client keeps its own (TOFU), like
  stock ssh. Pin host keys from the repo only for first contact over an untrusted network;
  an authenticated overlay network (WireGuard-based) already covers peers.

## Client side: generated `client_config`

`build` renders one `Host` block per host (address, user, aliases, hygiene options such as
`IdentitiesOnly`, keepalive, connection multiplexing). Each machine includes it from
`~/.ssh/config`. Three traps, all hit in practice:

1. The `Include` must come **before every `Host` line** — OpenSSH expands `Include` only in
   the global context; after a `Host` line it silently applies only to that block's pattern.
   Probe with `ssh -G <host> | grep -E '^(hostname|user|controlmaster) '`.
2. You cannot re-point an alias the bundle defines from a later block. Mint your own alias
   (e.g. a jump-host alias for a NAT'd client) and add `ProxyJump` to the bundle's aliases.
3. The tool dials raw `addr` values from `hosts.yaml`, not aliases — a `Host` pattern that
   lists only aliases makes audit/deploy time out while LOOKING healthy whenever a
   multiplexed socket from an alias connection is alive. Add the raw addresses to the same
   `Host` line; re-test after deleting the control sockets.

`ssh -G <host>` is the answer to "what will ssh actually do".

## Bootstrap gap

A host where `audit` says `Permission denied (publickey,password)` was never bootstrapped.
Use a sanctioned one-time password path (askpass reading a protected file — never
`sshpass`, never a password on a command line), install the agent key, verify with
`BatchMode=yes`, then `deploy <host> --apply` does the rest. Write the procedure into an
ops skill; record the date in the host's doc.

## Know the boundary (lessons from an independent audit of this design)

A green `audit` means "this one user's one file matches the render" — nothing more. Design
for, or explicitly document as out of scope:

- **Revocation of untagged keys**: deleting a principal does not remove an identical key
  that also sits on a host untagged. Keep a `revoked` fingerprint list that `audit` flags
  and `deploy` removes regardless of tag.
- **root / privileged users' ACLs** are outside the model unless the tool manages them.
- **sshd policy** (`PermitRootLogin`, `PasswordAuthentication`, rate limits) and the
  **network path** to port 22 (forwards, DNAT, flat L2) decide exposure more than the ACL.
  Audit them with `sshd -T` and the firewall rules, not with this tool.
- **Every reachability plane** (LAN, overlay network, NAT forwards): audit dials one
  address per host; paths people actually use may be untested.
- **Harvest assurance**: test that every `collect.py` section is actually populated — a
  silently empty section turns the dashboard green by omission.
- **Grant tiers**: coarse groups mean one compromised key reaches everything in the group;
  tier groups by blast radius and record custody for every admin key.
- Document the boundary in the tool's README: "owns the inbound ACL for <user> per host;
  does not own sshd policy, root, or the network path".

## Non-goals (revisit when the estate grows)

- No SSH CA at small scale (≈10 hosts, a handful of keys) — tag-based revocation is
  simpler. Revisit when hosts double or people outside the team need access; the
  tag/bundle model survives a move to `TrustedUserCAKeys`.
- No private-key escrow; backup of private halves is each owner machine's job.
