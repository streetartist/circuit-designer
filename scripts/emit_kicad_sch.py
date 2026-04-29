#!/usr/bin/env python3
"""Emit a KiCad project scaffold from Circuit DSL.

The schematic is a review scaffold with labels and symbol placeholders. Open it
in KiCad and replace placeholders with library symbols before manufacturing.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path

from circuitdsl import load_dsl, validate, write_text


def clean_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)


def sch(data: dict) -> str:
    project = clean_name(str(data.get("project", {}).get("name", "circuit")))
    lines = [
        "(kicad_sch (version 20230121) (generator circuit-designer)",
        '  (paper "A4")',
        f'  (title_block (title "{project}"))',
    ]
    y = 25.4
    for comp in data.get("components", []):
        ref = str(comp.get("ref", "?"))
        ctype = str(comp.get("type", "component"))
        value = str(comp.get("value", comp.get("mpn", ctype)))
        uid = uuid.uuid5(uuid.NAMESPACE_URL, project + ref)
        lines.extend(
            [
                f'  (text "{ref} {ctype} {value}" (at 25.4 {y:.2f} 0)',
                '    (effects (font (size 1.27 1.27)) (justify left bottom))',
                f'    (uuid "{uid}")',
                "  )",
            ]
        )
        y += 7.62
    y += 5.08
    for net in data.get("nets", []):
        name = str(net.get("name", "?"))
        pins = ", ".join(str(p) for p in net.get("pins", []))
        uid = uuid.uuid5(uuid.NAMESPACE_URL, project + name + pins)
        lines.extend(
            [
                f'  (text "NET {name}: {pins}" (at 25.4 {y:.2f} 0)',
                '    (effects (font (size 1.0 1.0)) (justify left bottom))',
                f'    (uuid "{uid}")',
                "  )",
            ]
        )
        y += 6.0
    lines.append(")")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    data = load_dsl(args.dsl)
    errors = validate(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    out_dir = Path(args.out_dir)
    project = clean_name(str(data.get("project", {}).get("name", "circuit")))
    out_dir.mkdir(parents=True, exist_ok=True)
    write_text(out_dir / f"{project}.kicad_sch", sch(data))
    write_text(out_dir / f"{project}.kicad_pro", json.dumps({"meta": {"version": 1}, "project": {"name": project}}, indent=2))
    print(f"Wrote {out_dir / (project + '.kicad_pro')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
