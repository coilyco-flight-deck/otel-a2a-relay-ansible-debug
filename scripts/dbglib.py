"""Shared helpers for the o2r debug dispatcher (step / session / bless).

Off-the-shelf where it matters: the probe runs as a subprocess, `jc` parses its
output, `o2r` posts. The glue - path transforms, anonymize, diff - is pure
Python so there is no jq/jd dependency. YAML I/O - parser specs in, the
committed public tier out - goes through `yq` (already installed), so there is
still no PyYAML dependency.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

REDACT = "<redacted>"
IPV4 = re.compile(r"(?:\d{1,3}\.){3}\d{1,3}")
# IPv6: rough literal match (hex groups with at least one colon-pair).
IPV6 = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,}[0-9a-fA-F]{0,4}\b")


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def die(msg: str, code: int = 2) -> NoReturn:
    print(msg, file=sys.stderr)
    raise SystemExit(code)


def env_tuple() -> tuple[str, str]:
    src = os.environ.get("DBG_SOURCE") or die("set DBG_SOURCE (e.g. kais-macbook-pro)")
    tgt = os.environ.get("DBG_TARGET") or die("set DBG_TARGET (e.g. kai-server)")
    return src, tgt


def agent_name() -> str:
    try:
        return subprocess.run(
            ["coily", "agent-name"], capture_output=True, text=True, check=True
        ).stdout.strip() or "unknown-agent"
    except Exception:
        return "unknown-agent"


def session_file() -> Path:
    return repo_root() / ".session"


def active_channel() -> str | None:
    f = session_file()
    return f.read_text().strip() if f.exists() else None


# --- output tiers (public = committed YAML, normalized = local JSON) ---------
def tier_ext(tier: str) -> str:
    return "yml" if tier == "public" else "json"


def tier_file(base: Path, tier: str, name: str) -> Path:
    return base / tier / f"{name}.{tier_ext(tier)}"


def dump_doc(tier: str, obj: dict) -> str:
    """Serialize a tier doc with sorted keys. public -> YAML via yq (no PyYAML,
    matching the parser-spec read path); normalized -> JSON."""
    js = json.dumps(obj, indent=2, sort_keys=True)
    if tier != "public":
        return js + "\n"
    return subprocess.run(
        ["yq", "-p=json", "-o=yaml"], input=js, text=True,
        capture_output=True, check=True,
    ).stdout


def load_doc(tier: str, path: Path) -> dict:
    """Inverse of dump_doc: read a tier file back to a dict (public via yq)."""
    return _yq_json(path) if tier == "public" else json.loads(path.read_text())


def probe_purpose(cmd_id: str) -> str:
    """Human one-liner for a probe, from the registry's `desc` field."""
    reg = repo_root() / "parsers" / "_registry.yml"
    if reg.exists():
        entry = (_yq_json(reg).get("parsers") or {}).get(cmd_id) or {}
        if entry.get("desc"):
            return entry["desc"]
    return f"{cmd_id} probe"


def public_meta(src: str, tgt: str, cmd_id: str) -> dict:
    """Self-describing header stamped into every committed public-tier file, so
    the file explains itself out of its path context."""
    return {
        "source": src,
        "target": tgt,
        "probe": cmd_id,
        "tier": "public (anonymized, committed, posted to o2r)",
        "purpose": probe_purpose(cmd_id),
        "files": "baseline.yml = last blessed known-good; "
                 "current.yml = latest capture under debug",
        "pipeline": "scripts/step.py - capture once, parse thrice; see README.md",
    }


def render_public(meta: dict, result) -> str:
    """Envelope a public result with its meta + a banner line, as YAML. meta is
    identical across baseline/current, so only `result` drives the diff."""
    body = dump_doc("public", {"meta": meta, "result": result})
    return ("# o2r debug capture - 'meta' describes it, 'result' is the "
            "anonymized output.\n" + body)


# --- parser specs ------------------------------------------------------------
def _yq_json(path: Path) -> dict:
    out = subprocess.run(
        ["yq", "-o=json", str(path)], capture_output=True, text=True, check=True
    ).stdout
    return json.loads(out)


def _registry_file(cmd_id: str) -> Path:
    """Resolve cmd_id -> parser file via _registry.yml, else the <cmd_id>.yml
    convention. The registry's file mapping lets several ids (nc-ssh, nc-api)
    share one port-agnostic parser; the id still keys the capture."""
    reg = repo_root() / "parsers" / "_registry.yml"
    if reg.exists():
        entry = _yq_json(reg).get("parsers", {}).get(cmd_id)
        if entry and entry.get("file"):
            return repo_root() / entry["file"]
    return repo_root() / "parsers" / f"{cmd_id}.yml"


def load_parser(cmd_id: str) -> dict | None:
    """Read the parser registered for cmd_id via yq. None = no parser (the
    manual gate). Resolution goes through _registry.yml so ids can share a
    parser file (e.g. nc-ssh/nc-api -> nc-zv.yml)."""
    spec = _registry_file(cmd_id)
    if not spec.exists():
        return None
    return _yq_json(spec)


# --- path engine (jq-ish: ".a.b[].c", "[]" = list wildcard) ------------------
def _parse_path(path: str) -> list:
    toks: list = []
    for seg in path.strip().lstrip(".").split("."):
        m = re.match(r"^([^\[\]]*)((?:\[\])*)$", seg)
        if not m:
            raise ValueError(f"unparseable path segment: {seg!r}")
        name, brackets = m.group(1), m.group(2)
        if name:
            toks.append(("key", name))
        toks.extend([("wild",)] * (len(brackets) // 2))
    return toks


def _apply(obj, toks: list, action: str) -> None:
    """action: 'del' removes the leaf, 'redact' sets it to REDACT."""
    if not toks:
        return
    tok, rest = toks[0], toks[1:]
    if tok[0] == "key":
        if isinstance(obj, dict) and tok[1] in obj:
            if not rest:
                if action == "del":
                    obj.pop(tok[1], None)
                else:
                    obj[tok[1]] = REDACT
            else:
                _apply(obj[tok[1]], rest, action)
    elif tok[0] == "wild" and isinstance(obj, list):
        for item in obj:
            _apply(item, rest, action)


def normalize(full: dict, spec: dict) -> dict:
    """Drop volatile paths -> the committed, command-to-command tier."""
    doc = json.loads(json.dumps(full))  # deep copy
    for p in (spec.get("normalize") or {}).get("drop", []) or []:
        _apply(doc, _parse_path(p), "del")
    return doc


def _scrub_ips(o):
    if isinstance(o, dict):
        return {k: _scrub_ips(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_scrub_ips(v) for v in o]
    if isinstance(o, str):
        return IPV6.sub("<ip>", IPV4.sub("<ip>", o))
    return o


def anonymize(norm: dict, spec: dict) -> dict:
    """Redact named/opaque paths + scrub IP literals -> the public, posted tier."""
    doc = json.loads(json.dumps(norm))
    an = spec.get("anonymize") or {}
    for p in an.get("redact", []) or []:
        _apply(doc, _parse_path(p), "redact")
    if an.get("ip_scrub"):
        return _scrub_ips(doc)  # type: ignore[return-value]
    return doc


# --- pure-Python structural diff (replaces jd) -------------------------------
def _c(v) -> str:
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def _jp(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def diff_json(a, b, path: str = "") -> list[str]:
    out: list[str] = []
    # Numbers compare by value, not type: the YAML public tier round-trips 0.0
    # back as int 0, so an int/float type split is not a real change.
    if _num(a) and _num(b):
        return [f"~ {path or '.'}: {_c(a)} -> {_c(b)}"] if a != b else out
    if type(a) is not type(b):
        return [f"~ {path or '.'}: {_c(a)} -> {_c(b)}"]
    if isinstance(a, dict):
        for k in sorted(a.keys() - b.keys()):
            out.append(f"- {_jp(path, k)}")
        for k in sorted(b.keys() - a.keys()):
            out.append(f"+ {_jp(path, k)}: {_c(b[k])}")
        for k in sorted(a.keys() & b.keys()):
            out += diff_json(a[k], b[k], _jp(path, k))
    elif isinstance(a, list):
        for i in range(min(len(a), len(b))):
            out += diff_json(a[i], b[i], f"{path}[{i}]")
        for i in range(len(a), len(b)):
            out.append(f"+ {path}[{i}]: {_c(b[i])}")
        for i in range(len(b), len(a)):
            out.append(f"- {path}[{i}]")
    elif a != b:
        out.append(f"~ {path or '.'}: {_c(a)} -> {_c(b)}")
    return out


# --- o2r ---------------------------------------------------------------------
def o2r_post(channel: str, kind: str, payload: dict) -> None:
    subprocess.run(
        ["o2r", "channel", "post", channel, "--kind", kind,
         "--author", agent_name(), "--payload", "-"],
        input=json.dumps(payload), text=True, check=True,
    )
