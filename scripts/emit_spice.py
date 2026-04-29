#!/usr/bin/env python3
"""Emit a basic SPICE netlist from Circuit DSL."""

from __future__ import annotations

import argparse
import sys

from circuitdsl import load_dsl, normalize_spice_node, pin_to_net, spice_value, validate, write_text


PIN_ALIASES = {
    "1": "1",
    "2": "2",
    "+": "plus",
    "-": "minus",
    "p": "plus",
    "n": "minus",
    "pos": "plus",
    "neg": "minus",
    "out": "out",
    "v+": "vplus",
    "v-": "vminus",
}


def node(pin_map: dict[str, str], ref: str, *pins: str) -> str:
    candidates = [f"{ref}.{p}" for p in pins]
    for candidate in candidates:
        if candidate in pin_map:
            return normalize_spice_node(pin_map[candidate])
    return "NC_" + ref + "_" + pins[0].replace("+", "P").replace("-", "N")


def emit(data: dict) -> str:
    pin_map = pin_to_net(data)
    title = data.get("project", {}).get("name", "circuit")
    lines = [f"* {title}", "* Generated from Circuit DSL"]
    for comp in data.get("components", []):
        ref = str(comp["ref"])
        ctype = str(comp.get("type", "")).lower()
        value = spice_value(comp.get("value", ""))
        if ctype == "resistor":
            lines.append(f"R{ref.lstrip('R')} {node(pin_map, ref, '1', 'a', 'plus', 'p')} {node(pin_map, ref, '2', 'b', 'minus', 'n')} {value}")
        elif ctype == "capacitor":
            lines.append(f"C{ref.lstrip('C')} {node(pin_map, ref, '1', 'a', 'plus', 'p')} {node(pin_map, ref, '2', 'b', 'minus', 'n')} {value}")
        elif ctype == "inductor":
            lines.append(f"L{ref.lstrip('L')} {node(pin_map, ref, '1', 'a', 'plus', 'p')} {node(pin_map, ref, '2', 'b', 'minus', 'n')} {value}")
        elif ctype in {"vsource", "voltage_source"}:
            spec = comp.get("spice", f"DC {value or comp.get('dc', 0)}")
            lines.append(f"V{ref.lstrip('V')} {node(pin_map, ref, '+', 'p', '1')} {node(pin_map, ref, '-', 'n', '2')} {spec}")
        elif ctype in {"isource", "current_source"}:
            spec = comp.get("spice", f"DC {value or comp.get('dc', 0)}")
            lines.append(f"I{ref.lstrip('I')} {node(pin_map, ref, '+', 'p', '1')} {node(pin_map, ref, '-', 'n', '2')} {spec}")
        elif ctype == "diode":
            model = comp.get("model", "DDEFAULT")
            lines.append(f"D{ref.lstrip('D')} {node(pin_map, ref, 'a', '1', '+')} {node(pin_map, ref, 'k', '2', '-')} {model}")
        elif ctype == "opamp":
            gain = comp.get("gain", "1e6")
            lines.append(f"E{ref} {node(pin_map, ref, 'out', '1')} 0 {node(pin_map, ref, '+', 'plus', '3')} {node(pin_map, ref, '-', 'minus', '2')} {gain}")
        elif "spice_line" in comp:
            lines.append(str(comp["spice_line"]))
        else:
            lines.append(f"* Unsupported for SPICE: {ref} type={ctype}")
    models = data.get("models", [])
    if models:
        lines.append("")
        for model in models:
            lines.append(str(model))
    sim = data.get("simulation", [])
    if isinstance(sim, dict):
        sim = [sim]
    if sim:
        lines.append("")
    for analysis in sim:
        if not isinstance(analysis, dict):
            continue
        atype = analysis.get("type")
        if atype == "op":
            lines.append(".op")
        elif atype == "transient":
            step = analysis.get("step", "10u")
            stop = analysis.get("stop", "10m")
            lines.append(f".tran {step} {stop}")
        elif atype == "ac":
            points = analysis.get("points", 100)
            start = analysis.get("start", 1)
            stop = analysis.get("stop", "1Meg")
            lines.append(f".ac dec {points} {start} {stop}")
    lines.append(".end")
    return "\n".join(lines) + "\n"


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
    write_text(args.out, emit(data))
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
