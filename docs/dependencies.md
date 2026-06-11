# Dependencies and setup

The dispatcher is Python 3 glue (`scripts/{step,session,bless,battery}.py` + `scripts/dbglib.py`). Probing stays off-the-shelf: the probe runs as a subprocess and `jc` parses its output. Path transforms, anonymize, and diff are pure Python - no `jq`/`jd`/PyYAML. Parser specs and `battery.yml` are read via `yq -o=json`. There is no Ansible dependency - the battery is a plain Python loop over `battery.yml`.

## Brew deps via ward

Deps are declared in the [`Brewfile`](../Brewfile) and installed through `ward`'s audited brew wrapper (this repo's cli-guard gate, not coily):

```bash
ward exec check    # answerable: are deps satisfied? (read-only)
ward exec deps     # install everything in the Brewfile (idempotent)
```

Both route `make` → `ward pkg brew bundle [check]`, so the brew run is audited (rows `pkg.brew.bundle` in `~/.coily/audit/`). Needs a `ward` with the `pkg` verb (ward#53). `jc` is normally the only missing formula. `python3`, `yq`, `tailscale` are usually already present. `o2r` installs separately (no public tap yet - release asset).

## o2r relay

`o2r` needs a reachable relay (`O2R_BASE_URL`, default `http://api` tailnet sidecar) and AWS creds for its SSM bearer token. See the [o2r CLI](https://forgejo.coilysiren.me/coilyco-flight-deck/otel-a2a-relay-cli).
