#!/usr/bin/env python3
"""step - capture-once / parse-thrice debug step dispatcher.

Runs a probe EXACTLY ONCE, saves the raw capture (literal invocation + full
output), then derives three tiers by PARSING the saved raw - it never re-runs
the command. Parsers are pure functions over saved raw, so fixing a parser
re-derives the tiers without re-probing.

    raw        -> outputs/<src>__<tgt>/<id>/raw/NNNN.{cmd,out}   (gitignored)
    normalized -> normalized/current.json   (volatile dropped; diff substrate, local)
    public     -> public/current.yml        (normalized + anonymized; committed + -> o2r)

Only the public diff is posted to o2r. No parser for the command-id => HALT.

Usage: scripts/step.py <command-id> -- <command...>
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbglib as d  # noqa: E402


def main(argv: list[str]) -> int:
    if len(argv) < 3 or "--" not in argv:
        d.die("usage: step <command-id> -- <command...>")
    cmd_id = argv[0]
    cmd = argv[argv.index("--") + 1:]
    if not cmd:
        d.die("step: no command after --")

    src, tgt = d.env_tuple()
    chan = d.active_channel()
    if not chan:
        d.die("step: no active session - run scripts/session.py start first")

    spec = d.load_parser(cmd_id)
    if spec is None:
        d.die(
            f"HALT: no parser for command-id {cmd_id!r}.\n"
            "The first run of a new command requires a hand-authored parser (the\n"
            "manual layer). Nothing was run, nothing posted - un-parsed means\n"
            f"un-anonymized. Author parsers/{cmd_id}.yml (copy parsers/ping.yml),\n"
            "register it in parsers/_registry.yml, then re-run.",
            code=3,
        )

    base = d.repo_root() / "outputs" / f"{src}__{tgt}" / cmd_id
    for sub in ("raw", "normalized", "public"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    seq = f"{len(list((base / 'raw').glob('*.out'))) + 1:04d}"

    # 1. capture ONCE: literal invocation + full output(+rc)
    (base / "raw" / f"{seq}.cmd").write_text(" ".join(cmd) + "\n")
    run = subprocess.run(cmd, capture_output=True, text=True)
    raw_out = (run.stdout or "") + (run.stderr or "")
    (base / "raw" / f"{seq}.out").write_text(f"{raw_out}# rc={run.returncode}\n")

    # 2. parse SAVED raw to JSON, never re-running. jc normalizes by default,
    #    non-jc commands (kubectl /readyz) use normalize.text - raw lines + rc.
    norm_spec = spec.get("normalize") or {}
    jc_parser = norm_spec.get("jc")
    if jc_parser:
        try:
            full_txt = subprocess.run(
                ["jc", f"--{jc_parser}"], input=raw_out, text=True,
                capture_output=True, check=True,
            ).stdout
        except FileNotFoundError:
            d.die("step: `jc` not found - brew install jc")
        except subprocess.CalledProcessError as e:
            d.die(f"step: jc --{jc_parser} failed: {e.stderr.strip()}")
        full = json.loads(full_txt)
    elif norm_spec.get("text"):
        full = {"lines": [ln for ln in raw_out.splitlines() if ln.strip()],
                "rc": run.returncode}
    else:
        d.die(f"step: parser {cmd_id}.yml has no normalize.jc or normalize.text "
              "(author one)", code=3)

    # 3 + 4. derive normalized (local JSON diff substrate) and public tiers. The
    #        public tier is YAML wrapped in a self-describing meta envelope.
    norm = d.normalize(full, spec)
    pub = d.anonymize(norm, spec)
    meta = d.public_meta(src, tgt, cmd_id)
    d.tier_file(base, "normalized", "current").write_text(d.dump_doc("normalized", norm))
    d.tier_file(base, "public", "current").write_text(d.render_public(meta, pub))

    # 5. baseline bootstrap, then diff. meta is constant, so diff only `result`.
    for tier in ("normalized", "public"):
        bl = d.tier_file(base, tier, "baseline")
        if not bl.exists():
            bl.write_text(d.tier_file(base, tier, "current").read_text())
    pub_baseline = d.load_doc("public", d.tier_file(base, "public", "baseline"))["result"]
    diff_lines = d.diff_json(pub_baseline, pub)
    diff = "\n".join(diff_lines) if diff_lines else "(no change vs baseline)"

    # 6. post ONLY {command_id, public diff} to o2r (the crux)
    d.o2r_post(chan, "log", {"command_id": cmd_id, "diff": diff})
    print(f"step {cmd_id}: rc={run.returncode}, raw seq {seq}, posted public diff to o2r channel {chan}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
