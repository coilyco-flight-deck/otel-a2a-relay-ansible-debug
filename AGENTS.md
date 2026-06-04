# AGENTS.md - otel-a2a-relay-ansible-debug

Agent operating context for this repo. Public-safe base rules compose in from `agentic-os/AGENTS.md`.

## What this repo is

An o2r-focused localhost Ansible debugging playbook. The o2r channel is the deliverable, not the playbook. See [README.md](README.md).

## Hard rules for agents working here

- **"start a debugging session" is a trigger phrase.** On it, run `scripts/session.py start` to create the o2r channel and seed the charter before any probe. Stash the channel id in `.session` (gitignored).
- **Never run a probe outside `scripts/step.py`.** No raw `ping`/`traceroute`/`dig` in a debug context. STEP is the only path because it is the only thing that anonymizes before posting.
- **Capture once, parse thrice.** Never re-run a command to refresh output. Re-derive tiers from the saved `raw/` capture by re-running the parser.
- **No parser ⇒ halt and author one.** Do not hand-edit output to anonymize it for a one-off. Write the `parsers/<id>.yml` rule so it is programmatic and reused.
- **Only the public tier reaches o2r.** Never post raw or normalized JSON, never post a baseline, never post an IP/FQDN/timestamp. One post per step: `{command_id, diff}`.
- **Friendly names are fine, opaque values are not.** `kai-server`, `kais-macbook-pro` hardcode fine. Tailnet IPs/FQDNs are opaque - resolve from SSM at runtime, never commit, and the anonymizer scrubs them from the public tier.

## Layout

- `site.yml` - the localhost debugging play (sequence of STEP tasks).
- `roles/step/` - thin Ansible wrapper over `scripts/step.py`.
- `scripts/{session,step,bless}.py` - the dispatcher surface.
- `parsers/<id>.yml` + `parsers/_registry.yml` - the manual-first parser registry.
- `inventory/` - `(source, target)` tuples.
- `outputs/<src>__<tgt>/<cmd-id>/{raw,normalized,public}/` - per-command tiers.

## See also

- [docs/FEATURES.md](docs/FEATURES.md) - inventory of what ships today.
