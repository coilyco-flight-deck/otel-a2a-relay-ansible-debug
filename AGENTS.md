# AGENTS.md - otel-a2a-relay-ansible-debug

Agent operating context for this repo. Public-safe base rules compose in from `agentic-os/AGENTS.md`.

## Scope

An o2r-focused localhost Ansible debugging playbook. The o2r channel is the deliverable, not the playbook. See [README.md](README.md).

## Project shape

- `site.yml` - the localhost debugging play (sequence of STEP tasks).
- `roles/step/` - thin Ansible wrapper over `scripts/step.py`.
- `scripts/{session,step,bless}.py` + `scripts/dbglib.py` - the dispatcher surface.
- `parsers/<id>.yml` + `parsers/_registry.yml` - the manual-first parser registry.
- `inventory/` - `(source, target)` tuples. `outputs/<src>__<tgt>/<id>/{raw,normalized,public}/` - tiers.

## Repo boundaries

External-facing board repo, gated by `ward` (not coily). No `.coily/coily.yaml`. Public-safe content only - friendly names hardcode, opaque IPs/FQDNs resolve from SSM at runtime.

## Commands

Run dev verbs through `ward exec <verb>` (deps, check). Probes run only through `scripts/step.py`, never bare.

## Validation

Catalog pre-commit suite via `.pre-commit-config.yaml` (code-comments, catalog-trifecta, documentation-layout, and the rest). Run `pre-commit run --all-files` before committing.

## Safety

- **Never run a probe outside `scripts/step.py`.** STEP is the only path that anonymizes before posting.
- **Only the public tier reaches o2r.** Never post raw or normalized JSON, an IP, FQDN, or timestamp.
- **Friendly names fine, opaque values not.** Tailnet IPs/FQDNs resolve from SSM at runtime, never commit.

## Cross-repo contracts

- **"start a debugging session"** triggers `scripts/session.py start` (creates the o2r channel, seeds the charter) before any probe. The channel id is stashed in `.session` (gitignored).
- **No parser means halt and author one.** Write `parsers/<id>.yml` so normalize and anonymize are programmatic and reused.

## Release

Canonical history lives on Forgejo. Conventional commits. Land on the merged branch, never `--no-verify`.

## Agent rules

- **Capture once, parse thrice.** Never re-run a command to refresh output. Re-derive tiers from the saved `raw/` capture.
- Pronouns she/her. Voice and name-the-actor rules per the composed base AGENTS.

## See also

- [README.md](README.md) - mental model, usage, pipeline.
- [docs/FEATURES.md](docs/FEATURES.md) - inventory of what ships today.
- [.ward/ward.yaml](.ward/ward.yaml) - allowlisted dev commands.

Catalog-trifecta convention from [coilysiren/agentic-os#59](https://forgejo.coilysiren.me/coilyco-flight-deck/agentic-os).
