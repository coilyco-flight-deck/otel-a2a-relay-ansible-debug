# FEATURES - otel-a2a-relay-debug

Inventory of what ships today. Status: **v0 scaffold, unverified end-to-end.**

## Ships

- **Repo skeleton + doctrine** - README, AGENTS, this file, layout.
- **Design note: o2r coupling** - [docs/o2r-coupling.md](o2r-coupling.md) records why o2r is the observability sink (step 6 of 6, fails non-destructively) rather than the runtime critical path, and where the one setup-time dependency sits.
- **`scripts/step.py`** (Python) - capture-once / parse-thrice dispatcher: saves raw (`cmd`+`out`), derives normalized + public by parsing saved raw, diffs vs baseline, posts the public diff to o2r. No parser → `exit 3` halt.
- **`scripts/session.py`** (Python) - `start` creates the o2r channel + seeds the charter spec, `close` closes it.
- **`scripts/bless.py`** (Python) - promotes `current → baseline` per tier.
- **`scripts/dbglib.py`** - shared core: path engine, normalize/anonymize, pure-Python structural diff, o2r post. Transform + diff logic is unit-tested.
- **Parser registry** - `parsers/_registry.yml` + `parsers/ping.yml`, `parsers/traceroute.yml`, `parsers/kubectl-readyz.yml`, `parsers/kubectl-pods.yml`. jc-based normalize + redact/ip-scrub anonymize. Per-parser rationale in [docs/parsers.md](parsers.md).
- **On-box k3s root-cause battery** - `parsers/k3s-service.yml`, `parsers/k3s-journal.yml`, `parsers/host-pressure.yml`, `parsers/recent-reboots.yml` (`normalize.text`, ip-scrub). Authored for the flapping-502 on-box C1 battery. Their `text` public tier still carries timestamps/opaque ids - not commit-safe until the anonymize stage is hardened (#3).
- **Non-jc text normalize** - `normalize.text: true` structures raw lines + rc for commands jc has no parser for (e.g. `kubectl get --raw=/readyz`). The first probe through it (apiserver `/readyz`) is verified end-to-end.
- **`battery.yml` + `scripts/battery.py`** - the probe battery as data (ordered `{id, cmd}` rows with env-placeholder expansion) swept by a plain Python loop over `step.py`. Replaced the retired Ansible `site.yml` / `roles/step` / `inventory` (de-ansibled). `scripts/battery.py ping dig` runs a named subset.

## Not yet

- **End-to-end smoke test** - the ping and kubectl-readyz probes are verified end-to-end against a live relay; the full `battery.yml` sweep is not.
- **ACTION registry** - mutating steps (pseudo-reboot etc.) are not implemented. Read-only probes only. Actions are granted explicitly, one at a time.
- **Parsers beyond ping/traceroute** - `tailscale ping`, `dig`/`getent`, `nc` parsers are authored on first run (manual-first gate).
- **Trust envelope** - o2r posts are plain create/post (relay trust phase not landed upstream).

## See also

- [README.md](../README.md) - mental model and usage.
- [AGENTS.md](../AGENTS.md) - agent operating context.
- [.ward/ward.yaml](../.ward/ward.yaml) - allowlisted dev commands.

Catalog-trifecta convention from [coilysiren/agentic-os#59](https://forgejo.coilysiren.me/coilyco-flight-deck/agentic-os).
