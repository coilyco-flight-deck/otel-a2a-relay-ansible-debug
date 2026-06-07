#!/usr/bin/env python3
"""bless - promote current -> baseline for a command-id, both tiers.

Run when the current run is confirmed healthy: it becomes the new
operational-correctness baseline future diffs compare against.

Usage: scripts/bless.py <command-id>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbglib as d  # noqa: E402


def main(cmd_id: str) -> int:
    src, tgt = d.env_tuple()
    base = d.repo_root() / "outputs" / f"{src}__{tgt}" / cmd_id
    for tier in ("normalized", "public"):
        cur = d.tier_file(base, tier, "current")
        if not cur.exists():
            d.die(f"bless: no current {tier} for {cmd_id}", code=1)
        d.tier_file(base, tier, "baseline").write_text(cur.read_text())
    print(f"blessed {cmd_id}: current -> baseline (normalized + public)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        d.die("usage: bless <command-id>")
    raise SystemExit(main(sys.argv[1]))
