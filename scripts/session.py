#!/usr/bin/env python3
"""session - open/close the o2r channel that IS this debug session.

    session start  -> create channel, seed the charter spec, write .session
    session close  -> close the channel, clear .session

The channel is the crux: every scripts/step.py posts its public diff here.
"""
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbglib as d  # noqa: E402


def start() -> int:
    src, tgt = d.env_tuple()
    author = d.agent_name()
    # Friendly names only in the title (kai-server etc. are fine; no addresses).
    out = subprocess.run(
        ["o2r", "channel", "create", "--title", f"debug {src} -> {tgt}",
         "--created-by", author],
        capture_output=True, text=True, check=True,
    ).stdout
    print(out, end="")
    m = re.search(r"\b[A-Z0-9]{4}\b", out)
    if not m:
        d.die("session: could not parse channel id from o2r output", code=1)
    chan = m.group(0)
    d.session_file().write_text(chan)
    # Charter: protocol role + the tuple (friendly names). No opaque addresses.
    d.o2r_post(chan, "spec", {
        "intended_role": "worker", "source": src, "target": tgt,
        "purpose": "localhost ansible network debug; public diffs only",
    })
    print(f"session started: o2r channel {chan}  ({src} -> {tgt})")
    return 0


def close() -> int:
    chan = d.active_channel()
    if not chan:
        print("session: no active session", file=sys.stderr)
        return 0
    subprocess.run(["o2r", "channel", "close", chan], check=True)
    d.session_file().unlink(missing_ok=True)
    print(f"session closed: o2r channel {chan}")
    return 0


if __name__ == "__main__":
    sub = sys.argv[1] if len(sys.argv) > 1 else ""
    if sub == "start":
        raise SystemExit(start())
    if sub == "close":
        raise SystemExit(close())
    d.die("usage: session start|close")
