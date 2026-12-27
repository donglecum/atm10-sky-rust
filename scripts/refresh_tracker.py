#!/usr/bin/env python3
"""Rebuild tracker/atm10-tracker.csv and tracker/STATUS.md from the reference clones.

Usage:
    python scripts/refresh_tracker.py
    python scripts/refresh_tracker.py --refs D:/somewhere/horizon-refs

Inputs (read-only):
    <refs>/horizon/docs/modpacks/atm10-mods.csv   Horizon's classified inventory of ATM10 (495 jars, 494 ids)
    <refs>/horizon-mods/mods/*.toml               every project in the official Horizon registry
    tracker/registry-aliases.csv                  hand-made links where a registry id differs from the ATM10 id

Output:
    tracker/atm10-tracker.csv   one row per ATM10 mod. Upstream + registry columns are regenerated every run.
                                OUR columns (our_status, priority, assigned_to, port_dir, notes) are PRESERVED
                                from the previous file, so editing them by hand is safe.
    tracker/STATUS.md           counts, regenerated every run. Do not edit by hand.

Run scripts/update_refs.py first so the registry is fresh.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import pathlib
import re
import sys
import tomllib
from collections import Counter

PROJECT = pathlib.Path(__file__).resolve().parent.parent
TRACKER = PROJECT / "tracker" / "atm10-tracker.csv"
STATUS = PROJECT / "tracker" / "STATUS.md"
ALIASES = PROJECT / "tracker" / "registry-aliases.csv"

UPSTREAM_COLS = ["mod_id", "name", "atm10_version", "class", "tier", "confidence", "source", "license", "client", "server"]
DERIVED_COLS = ["license_verdict", "registry_ids", "registry_kind", "registry_version", "registry_updated",
                "registry_source", "registry_summary"]
OUR_COLS = ["our_status", "priority", "assigned_to", "port_dir", "notes"]
ALL_COLS = UPSTREAM_COLS + DERIVED_COLS + OUR_COLS

# todo: nobody ported it yet, it's in our queue.  use-existing: a registry port exists; we install it as is and
# don't work on it unless we decide to extend it (then set claimed/in-progress).  not-needed: Horizon covers it.
VALID_STATUS = {"todo", "use-existing", "not-needed", "claimed", "in-progress", "blocked", "partial", "done", "skip"}


def refs_dir(cli: str | None) -> pathlib.Path:
    if cli:
        return pathlib.Path(cli).expanduser().resolve()
    env = os.environ.get("HORIZON_REFS")
    return pathlib.Path(env).expanduser().resolve() if env else (pathlib.Path.home() / "horizon-refs").resolve()


def license_verdict(lic: str) -> str:
    """Rough first verdict. docs/06-licensing-and-clean-room.md is the authority; a human confirms before publishing."""
    s = lic.lower()
    if not s or s.startswith("unknown"):
        return "check-jar"
    if re.search(r"\bnc\b|-nc-|-nc$|noncommercial|non-commercial|\bnd\b|-nd-|-nd$|noderiv", s):
        return "do-not-publish"
    if "all-rights-reserved" in s or "arr" == s.strip():
        return "permission-needed"
    if re.search(r"agpl|lgpl|gpl|mpl|eupl|osl", s):
        return "publishable-same-licence"
    if re.search(r"mit|apache|bsd|cc0|unlicense|isc|zlib|cc-by", s):
        return "publishable"
    return "custom-read-it"


def load_registry(reg: pathlib.Path) -> dict[str, dict]:
    entries = {}
    for f in sorted((reg / "mods").glob("*.toml")):
        try:
            d = tomllib.loads(f.read_text(encoding="utf-8"))
        except Exception as exc:  # a broken entry must not stop the whole refresh
            print(f"warning: could not parse {f.name}: {exc}", file=sys.stderr)
            continue
        versions = d.get("versions") or [{}]
        v = versions[0]
        entries[d.get("id", f.stem)] = {
            "kind": d.get("kind", ""),
            "name": d.get("name", ""),
            "version": str(v.get("version", "")),
            "published": str(v.get("published", "")),
            "source": d.get("source", ""),
            "summary": " ".join(str(d.get("summary", "")).split())[:160],
        }
    return entries


def norm(s: str) -> str:
    s = re.sub(r"\(.*?\)", "", s.lower()).replace("unofficial", "").replace("horizon port", "")
    return re.sub(r"[^a-z0-9]", "", s)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refs", help="reference clone directory (default: $HORIZON_REFS or ~/horizon-refs)")
    args = ap.parse_args()
    refs = refs_dir(args.refs)

    inv = refs / "horizon" / "docs" / "modpacks" / "atm10-mods.csv"
    reg = refs / "horizon-mods"
    for p in (inv, reg / "mods"):
        if not p.exists():
            print(f"error: {p} not found. Run: python scripts/update_refs.py", file=sys.stderr)
            return 2

    registry = load_registry(reg)
    by_name: dict[str, list[str]] = {}
    for rid, e in registry.items():
        by_name.setdefault(norm(e["name"]), []).append(rid)

    aliases: dict[str, list[str]] = {}
    if ALIASES.exists():
        for row in csv.DictReader(ALIASES.open(encoding="utf-8")):
            if row.get("atm10_mod_id") and row.get("registry_id"):
                aliases.setdefault(row["atm10_mod_id"].strip(), []).append(row["registry_id"].strip())

    previous: dict[str, dict] = {}
    if TRACKER.exists():
        for row in csv.DictReader(TRACKER.open(encoding="utf-8")):
            previous[row["mod_id"]] = row

    out_rows = []
    for r in csv.DictReader(inv.open(encoding="utf-8")):
        mid = r["mod_id"]
        row = {
            "mod_id": mid, "name": r["name"], "atm10_version": r["version"], "class": r["class"], "tier": r["tier"],
            "confidence": r["confidence"], "source": r["source"], "license": r["license"],
            "client": r["client"], "server": r["server"],
        }
        cands: list[str] = []
        for k in [mid, f"{mid}_horizon", f"{mid}_hzn", f"{mid}_native", f"{mid}_port", *aliases.get(mid, []),
                  *by_name.get(norm(r["name"]), [])]:
            if k in registry and k not in cands:
                cands.append(k)
        first = registry[cands[0]] if cands else None
        row.update({
            "license_verdict": license_verdict(r["license"]),
            "registry_ids": ";".join(cands),
            "registry_kind": first["kind"] if first else "",
            "registry_version": first["version"] if first else "",
            "registry_updated": first["published"] if first else "",
            "registry_source": first["source"] if first else "",
            "registry_summary": first["summary"] if first else "",
        })
        old = previous.get(mid, {})
        for c in OUR_COLS:
            row[c] = old.get(c, "")
        if not row["our_status"]:
            row["our_status"] = "not-needed" if r["tier"] == "none" else "todo"
        # A port appeared in the registry for a mod nobody here has touched: take it off our queue.
        if row["our_status"] == "todo" and cands and not row["assigned_to"]:
            row["our_status"] = "use-existing"
        if row["our_status"] not in VALID_STATUS:
            print(f"warning: {mid}: unknown our_status '{row['our_status']}' (valid: {sorted(VALID_STATUS)})",
                  file=sys.stderr)
        out_rows.append(row)

    TRACKER.parent.mkdir(parents=True, exist_ok=True)
    with TRACKER.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=ALL_COLS)
        w.writeheader()
        w.writerows(out_rows)

    # ---- STATUS.md ----
    n = len(out_rows)
    with_reg = [r for r in out_rows if r["registry_ids"]]
    needs = [r for r in out_rows if r["tier"] != "none"]
    lines = [
        "# ATM10 → Horizon status (generated)",
        "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by `scripts/refresh_tracker.py`. **Do not edit by hand**; edit "
        "`tracker/atm10-tracker.csv` (our_* columns) and rerun.",
        "",
        f"- ATM10 mods in the inventory: **{n}**",
        f"- Need porting (tier ≠ none): **{len(needs)}**",
        f"- Already have an entry in the official Horizon registry: **{len(with_reg)}** "
        f"({sum(1 for r in with_reg if r['tier'] != 'none')} of those need porting). Most are partial *slices*: "
        "read the entry before assuming it is complete.",
        f"- Registry projects scanned: {len(registry)}",
        "",
        "## By our_status",
        "",
        "| our_status | count |", "|---|---:|",
    ]
    for k, v in sorted(Counter(r["our_status"] for r in out_rows).items(), key=lambda kv: -kv[1]):
        lines.append(f"| {k} | {v} |")
    lines += ["", "## By tier (needs porting only)", "", "| tier | mods | with registry entry | none yet |",
              "|---|---:|---:|---:|"]
    for tier in ["data", "logic", "machines", "deep", "client", "unknown"]:
        rows = [r for r in needs if (r["tier"] or "unknown") == tier]
        if rows:
            reg_n = sum(1 for r in rows if r["registry_ids"])
            lines.append(f"| {tier} | {len(rows)} | {reg_n} | {len(rows) - reg_n} |")
    lines += ["", "## By licence verdict (needs porting only)", "", "| verdict | count |", "|---|---:|"]
    for k, v in sorted(Counter(r["license_verdict"] for r in needs).items(), key=lambda kv: -kv[1]):
        lines.append(f"| {k} | {v} |")
    lines += ["", "## Data-tier mods with no registry entry yet (cheapest wins)", ""]
    easy = [r for r in needs if r["tier"] == "data" and not r["registry_ids"]]
    for r in easy:
        lines.append(f"- `{r['mod_id']}`: {r['name']} ({r['license_verdict']})")
    STATUS.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---- EXISTING-PORTS.md: every ATM10 mod someone already ported (check here before starting work) ----
    ported = sorted(with_reg, key=lambda r: r["mod_id"])
    ep = [
        "# ATM10 mods that already have a Horizon port (generated)",
        "",
        f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by `scripts/refresh_tracker.py` from the official registry. "
        "**Do not edit by hand.**",
        "",
        f"**{len(ported)} of {n}** ATM10 mods have an entry. Before working on any of these, read its registry file "
        "(`REFS/horizon-mods/mods/<registry id>.toml`): most are **partial** (a few machines/blocks so far), and its "
        "description lists what is not ported yet. Rule D-009: install it or extend it locally; never start over.",
        "",
        "- **mod** = a content or WebAssembly mod: installs directly from the launcher's mod browser.",
        "- **native-mod** = Rust source the launcher compiles on this PC: needs the human's OK to trust native code.",
        "",
        "| ATM10 mod | Registry id | Kind | Version | Updated | What it covers (registry summary) | our_status |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in ported:
        summary = r["registry_summary"].replace("|", "/")
        ep.append(f"| `{r['mod_id']}` {r['name']} | `{r['registry_ids']}` | {r['registry_kind']} | "
                  f"{r['registry_version']} | {r['registry_updated']} | {summary} | {r['our_status']} |")
    (PROJECT / "tracker" / "EXISTING-PORTS.md").write_text("\n".join(ep) + "\n", encoding="utf-8")

    print(f"wrote {TRACKER.relative_to(PROJECT)} ({n} rows, {len(with_reg)} with registry entries)")
    print(f"wrote {STATUS.relative_to(PROJECT)}")
    print("wrote tracker/EXISTING-PORTS.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
