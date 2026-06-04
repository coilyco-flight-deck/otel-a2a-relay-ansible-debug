# FEATURES - otel-a2a-relay-ansible-debug

Inventory of what ships today. Status: **v0 scaffold, unverified end-to-end.**

## Ships

- **Repo skeleton + doctrine** - README, AGENTS, this file, layout.
- **`scripts/step`** - capture-once / parse-thrice dispatcher: saves raw (`cmd`+`out`), derives normalized + public by parsing saved raw, diffs vs baseline, posts the public diff to o2r. Written, not yet smoke-tested.
- **`scripts/session`** - `start` creates the o2r channel + seeds the charter spec, `close` closes it.
- **`scripts/bless`** - promotes `current → baseline` per tier.
- **Parser registry** - `parsers/_registry.yml` + `parsers/ping.yml`, `parsers/traceroute.yml`. jc-based normalize + redact/ip-scrub anonymize.
- **`site.yml`** - localhost play wiring a starter probe battery (ping, traceroute, tailscale ping, DNS).

## Not yet

- **End-to-end smoke test** - blocked on `brew install jc jd`.
- **ACTION registry** - mutating steps (pseudo-reboot etc.) are not implemented. Read-only probes only. Actions are granted explicitly, one at a time.
- **Parsers beyond ping/traceroute** - `tailscale ping`, `dig`/`getent`, `nc` parsers are authored on first run (manual-first gate).
- **Forgejo remote** - local git only until pushed.
- **Trust envelope** - o2r posts are plain create/post (relay trust phase not landed upstream).
