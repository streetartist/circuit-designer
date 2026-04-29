#!/usr/bin/env python3
"""Render analog schematic_intent motifs with Schemdraw symbols."""

from __future__ import annotations

import argparse
import sys

from circuitdsl import load_dsl, validate
from schematic_motifs import render_motif_intent, setup_drawing


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    data = load_dsl(args.dsl)
    errors = validate(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    if not isinstance(data.get("schematic_intent"), dict):
        print("ERROR: DSL requires schematic_intent for Schemdraw rendering", file=sys.stderr)
        return 2
    try:
        ctx = setup_drawing(data)
        render_motif_intent(ctx)
        ctx.drawing.save(args.out)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
