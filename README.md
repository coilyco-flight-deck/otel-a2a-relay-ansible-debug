# otel-a2a-relay-ansible-debug

An **o2r-focused, localhost-only Ansible debugging playbook**. The point of this repo is not the playbook - it is the **o2r channel**. You run a debugging session, every step posts a clean anonymized diff to an [otel-a2a-relay](https://forgejo.coilysiren.me/coilyco-flight-deck/otel-a2a-relay) Agent Channel, and a human or another agent **watches the channel to see what the debugging looks like**.

Status: **v0 scaffold.** The Python transform/diff core is unit-tested; the full pipeline is unverified end-to-end (needs `jc` installed and a reachable relay, see Dependencies).

## Mental model

- **Every session is a `(source, target)` tuple.** Localhost Ansible: `source` is the node running the play, `target` is the tailnet host under debug. Outputs are keyed `outputs/<source>__<target>/`.
- **o2r is the crux.** The channel carries the story. It never sees a timestamp, a line number, or an IP.
- **STEP is not a choice.** Every probe runs through `scripts/step.py`. There is no raw-probe path, because a raw probe is un-anonymized and would leak into the channel.

## Capture once, parse thrice

A command runs **exactly once**. `scripts/step.py` first saves the capture verbatim, then derives three tiers by **parsing the saved capture** - it never re-runs the command (re-running `ping` gives different numbers and breaks the diff). Parsers are pure functions over saved raw, so fixing a parser re-derives the tiers without re-probing.

| tier | scrubbed | committed | destination |
|---|---|---|---|
| **raw** | nothing | no (gitignored) | `raw/NNNN.{cmd,out}`, saved every run |
| **normalized** | timestamps, line numbers, RTT, volatile fields | no (gitignored) | `normalized/{baseline,current}.json` - the diff substrate, **local only** (still holds real IPs/names - volatile is dropped, sensitive is not) |
| **public** | normalized **+** IPs, FQDNs, hostnames, named ids → placeholders | yes | `public/{baseline,current}.json` - **the only thing posted to o2r** |

Two-file retention per tier: `baseline` (last blessed known-good) + `current` (under debug). `scripts/bless.py` promotes `current → baseline`. Raw and normalized stay local (gitignored); only the scrubbed `public` tier is committed, because normalized still carries real IPs/names and only `public` is anonymized.

## The parser layer is a manual-first gate

Each command-id has a parser at `parsers/<id>.yml` defining its **normalize** and **anonymize** rules. `jc` is the default normalizer (`jc --ping`); commands `jc` doesn't cover declare a `normalize.jq_raw` rule instead. **The first run of a new command has no parser, so STEP halts** and you hand-author the rule (the manual layer), commit it, then re-run. The playbook **refuses to post un-parsed output** - fail-closed, because un-parsed means un-anonymized.

## Usage

```bash
export DBG_SOURCE=kais-macbook-pro DBG_TARGET=kai-server
scripts/session.py start                 # creates the o2r channel, seeds the charter
scripts/step.py ping -- ping -c3 <host>  # capture once, parse thrice, post public diff
scripts/bless.py ping                    # promote current -> baseline when healthy
scripts/session.py close
```

Or drive the whole probe battery via the play: `ansible-playbook site.yml`.

## Dependencies

The dispatcher is Python 3 glue (`scripts/{step,session,bless}.py` + `scripts/dbglib.py`). Probing stays off-the-shelf: the probe runs as a subprocess and `jc` parses its output. Path transforms, anonymize, and diff are pure Python - no `jq`/`jd`/PyYAML. Parser specs are read via `yq -o=json`.

Deps are declared in the [`Brewfile`](Brewfile) and installed through `ward`'s audited brew wrapper (this repo's cli-guard gate, not coily):

```bash
ward exec check    # answerable: are deps satisfied? (read-only)
ward exec deps     # install everything in the Brewfile (idempotent)
```

Both route `make` → `ward pkg brew bundle [check]`, so the brew run is audited (rows `pkg.brew.bundle` in `~/.coily/audit/`). Needs a `ward` with the `pkg` verb (ward#53). `jc` is normally the only missing formula; `python3`, `ansible`, `yq`, `tailscale` are usually already present. `o2r` installs separately (no public tap yet - release asset).

`o2r` needs a reachable relay (`O2R_BASE_URL`, default `http://api` tailnet sidecar) and AWS creds for its SSM bearer token. See the [o2r CLI](https://forgejo.coilysiren.me/coilyco-flight-deck/otel-a2a-relay-cli).

## See also

- [AGENTS.md](AGENTS.md) - agent operating context for this repo.
- [docs/FEATURES.md](docs/FEATURES.md) - inventory of what ships today.
- [docs/o2r-coupling.md](docs/o2r-coupling.md) - design note: o2r is the witness layer, not the runtime critical path.
