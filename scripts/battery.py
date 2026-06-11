#!/usr/bin/env python3
"""battery - sweep the probe battery, one capture-once STEP per row.

The de-ansibled replacement for the old `site.yml` play. The battery is now
DATA (battery.yml); this script is the loop. Each row runs through
scripts/step.py (capture-once / parse-thrice / post), so there is still no
raw-probe path - the anonymize gate is unchanged. Requires an open session
(scripts/session.py start) and DBG_TARGET_ADDR resolved from SSM.

Placeholders in battery.yml expand from env: {target_addr} <- DBG_TARGET_ADDR,
{target} <- DBG_TARGET, {target_user} <- DBG_TARGET_USER (default kai).

Usage: scripts/battery.py            # run the whole battery in order
       scripts/battery.py ping dig   # run only the named probe ids
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbglib as d  # noqa: E402


def main(argv: list[str]) -> int:
    src, tgt = d.env_tuple()
    if not d.active_channel():
        d.die("battery: no active session - run scripts/session.py start first")
    addr = os.environ.get("DBG_TARGET_ADDR", "")
    if not addr:
        d.die("battery: set DBG_TARGET_ADDR (tailnet ip/fqdn); resolve from "
              "SSM, do not commit it")

    env = {
        "target_addr": addr,
        "target": tgt,
        "target_user": os.environ.get("DBG_TARGET_USER") or "kai",
    }
    only = set(argv)
    step = d.repo_root() / "scripts" / "step.py"
    rows = [r for r in d.load_battery() if not only or r["id"] in only]
    if only:
        missing = only - {r["id"] for r in d.load_battery()}
        if missing:
            d.die(f"battery: unknown probe id(s): {', '.join(sorted(missing))}")

    print(f"battery: {src} -> {tgt} ({len(rows)} probes)")
    worst = 0
    for row in rows:
        cmd = [str(tok).format(**env) for tok in row["cmd"]]
        # Run each probe via step.py (the path the README documents by hand). A
        # failed step is recorded and the sweep continues past the dead probe.
        rc = subprocess.run([sys.executable, str(step), row["id"], "--", *cmd]).returncode
        if rc != 0:
            print(f"battery: step {row['id']} exited {rc}", file=sys.stderr)
            worst = worst or rc
    print(f"battery complete. Review the o2r channel, then bless green probes: "
          f"scripts/bless.py <id>")
    return worst


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
