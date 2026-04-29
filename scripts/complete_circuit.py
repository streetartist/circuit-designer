#!/usr/bin/env python3
"""Complete common Circuit DSL topologies with required parts and intent."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from typing import Any

from circuitdsl import component_map, load_dsl, net_map, validate, write_text


def add_assumption(data: dict[str, Any], added: str, reason: str, default: str = "", review_required: bool = True) -> None:
    data.setdefault("assumptions", [])
    item = {"added": added, "reason": reason, "review_required": review_required}
    if default:
        item["default"] = default
    if item not in data["assumptions"]:
        data["assumptions"].append(item)


def ensure_component(data: dict[str, Any], ref: str, ctype: str, **fields: Any) -> None:
    comps = component_map(data)
    if ref in comps:
        return
    comp = {"ref": ref, "type": ctype}
    comp.update(fields)
    data.setdefault("components", []).append(comp)
    add_assumption(data, ref, f"Added required {ctype} for {infer_topology(data)}", str(fields.get("value", "")))


def ensure_net(data: dict[str, Any], name: str, pins: list[str]) -> None:
    nets = net_map(data)
    if name in nets:
        existing = set(nets[name])
        changed = False
        for pin in pins:
            if pin not in existing:
                for net in data["nets"]:
                    if net.get("name") == name:
                        net.setdefault("pins", []).append(pin)
                        changed = True
                        break
        if changed:
            add_assumption(data, f"net {name}", "Added missing pins to existing required net")
        return
    data.setdefault("nets", []).append({"name": name, "pins": pins})
    add_assumption(data, f"net {name}", "Added required net for topology")


def infer_topology(data: dict[str, Any]) -> str:
    intent = data.get("schematic_intent")
    if isinstance(intent, dict) and intent.get("topology"):
        return str(intent["topology"])
    text = json.dumps(data.get("requirements", {})).lower()
    comps = component_map(data)
    types = {str(c.get("type", "")).lower() for c in comps.values()}
    if "buck" in text or {"inductor", "diode"}.issubset(types):
        return "buck_converter_async"
    if "wien" in text:
        return "wien_bridge_oscillator"
    if "opamp" in types or "op-amp" in text or "non-inverting" in text:
        return "opamp_non_inverting_amplifier"
    return "unknown"


def ensure_intent(data: dict[str, Any], topology: str) -> dict[str, Any]:
    intent = data.setdefault("schematic_intent", {})
    intent.setdefault("topology", topology)
    intent.setdefault("flow", "left_to_right")
    intent.setdefault("motifs", [])
    return intent


def motifs_by_type(intent: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for motif in intent.get("motifs", []):
        out.setdefault(str(motif.get("type")), []).append(motif)
    return out


def ensure_motif(intent: dict[str, Any], motif: dict[str, Any]) -> None:
    existing = intent.setdefault("motifs", [])
    for current in existing:
        if current.get("type") == motif.get("type") and current.get("component") == motif.get("component") and current.get("from") == motif.get("from") and current.get("to") == motif.get("to"):
            for key, value in motif.items():
                current.setdefault(key, value)
            return
    existing.append(motif)


def complete_buck(data: dict[str, Any]) -> None:
    ensure_component(data, "VIN", "vsource", value="12", spice="DC 12")
    ensure_component(data, "SW1", "switch", role="high-side PWM switch")
    ensure_component(data, "D1", "diode", model="DSS14", role="freewheel Schottky diode")
    ensure_component(data, "L1", "inductor", value="47u")
    ensure_component(data, "C1", "capacitor", value="100u")
    ensure_component(data, "RL", "resistor", value="10")
    ensure_net(data, "VIN", ["VIN.+", "SW1.1"])
    ensure_net(data, "SW", ["SW1.2", "D1.k", "L1.1"])
    ensure_net(data, "VOUT", ["L1.2", "C1.1", "RL.1"])
    ensure_net(data, "GND", ["VIN.-", "D1.a", "C1.2", "RL.2"])
    data.setdefault("models", [])
    if not any("DSS14" in str(model) for model in data["models"]):
        data["models"].append(".model DSS14 D(Is=100n Rs=0.05 N=1.1 Cjo=120p)")
    intent = ensure_intent(data, "buck_converter_async")
    if not motifs_by_type(intent).get("buck_converter_async"):
        intent["motifs"].append(
            {
                "type": "buck_converter_async",
                "vin_source": "VIN",
                "switch": "SW1",
                "diode": "D1",
                "inductor": "L1",
                "capacitor": "C1",
                "load": "RL",
                "input": "VIN",
                "switch_node": "SW",
                "output": "VOUT",
                "ground": "GND",
            }
        )
        add_assumption(data, "buck_converter_async motif", "Added missing schematic motif for buck converter")
    add_assumption(data, "PWM/gate drive", "Buck topology still needs a real PWM controller or switch model", review_required=True)


def complete_non_inverting(data: dict[str, Any]) -> None:
    ensure_component(data, "U1", "opamp", mpn="TL072", gain="1e6")
    ensure_component(data, "R1", "resistor", value="10k")
    ensure_component(data, "R2", "resistor", value="22k")
    ensure_component(data, "RL", "resistor", value="10k")
    ensure_net(data, "IN", ["U1.+"])
    ensure_net(data, "OUT", ["U1.out", "R2.1", "RL.1"])
    ensure_net(data, "INV", ["U1.-", "R1.1", "R2.2"])
    ensure_net(data, "GND", ["R1.2", "RL.2"])
    ensure_net(data, "VCC", ["U1.v+"])
    ensure_net(data, "VEE", ["U1.v-"])
    intent = ensure_intent(data, "opamp_non_inverting_amplifier")
    intent.setdefault("main_stage", {"type": "non_inverting_opamp", "opamp": "U1", "plus_input": "IN", "minus_input": "INV", "output": "OUT"})
    ensure_motif(intent, {"type": "input_source", "to": "IN", "target": "opamp.plus"})
    ensure_motif(intent, {"type": "to_ground", "from": "INV", "ground": "GND", "component": "R1", "side": "below"})
    ensure_motif(intent, {"type": "feedback_resistor", "from": "OUT", "to": "INV", "component": "R2", "route": "outer_bottom"})
    ensure_motif(intent, {"type": "output_load", "from": "OUT", "ground": "GND", "load": "RL"})
    add_assumption(data, "opamp supply rails", "Added/checked VCC and VEE rail nets; real supplies and decoupling still need review")


def complete_wien(data: dict[str, Any]) -> None:
    ensure_component(data, "U1", "opamp", mpn="TL072", gain="1e6")
    ensure_component(data, "R1", "resistor", value="15.9k")
    ensure_component(data, "C1", "capacitor", value="10n")
    ensure_component(data, "R2", "resistor", value="15.9k")
    ensure_component(data, "C2", "capacitor", value="10n")
    ensure_component(data, "R3", "resistor", value="10k")
    ensure_component(data, "R4", "resistor", value="22k")
    ensure_component(data, "D1", "diode", model="D4148")
    ensure_component(data, "D2", "diode", model="D4148")
    ensure_component(data, "RL", "resistor", value="10k")
    ensure_net(data, "OUT", ["U1.out", "R1.1", "R4.1", "D1.a", "D2.k", "RL.1"])
    ensure_net(data, "RC_SERIES", ["R1.2", "C1.1"])
    ensure_net(data, "WIEN_MID", ["C1.2", "R2.1", "C2.1", "U1.+"])
    ensure_net(data, "INV", ["U1.-", "R3.1", "R4.2", "D1.k", "D2.a"])
    ensure_net(data, "GND", ["R2.2", "C2.2", "R3.2", "RL.2"])
    ensure_net(data, "VCC", ["U1.v+"])
    ensure_net(data, "VEE", ["U1.v-"])
    intent = ensure_intent(data, "wien_bridge_oscillator")
    intent.setdefault("main_stage", {"type": "non_inverting_opamp", "opamp": "U1", "plus_input": "WIEN_MID", "minus_input": "INV", "output": "OUT"})
    ensure_motif(intent, {"type": "wien_bridge", "from": "OUT", "to": "WIEN_MID", "ground": "GND", "series": ["R1", "C1"], "shunt_parallel": ["R2", "C2"]})
    ensure_motif(intent, {"type": "to_ground", "from": "INV", "ground": "GND", "component": "R3", "side": "left"})
    ensure_motif(intent, {"type": "feedback_resistor", "from": "OUT", "to": "INV", "component": "R4", "route": "outer_bottom"})
    ensure_motif(intent, {"type": "antiparallel_diode_clamp", "from": "OUT", "to": "INV", "diodes": ["D1", "D2"], "route": "outer_bottom"})
    ensure_motif(intent, {"type": "output_load", "from": "OUT", "ground": "GND", "load": "RL"})
    add_assumption(data, "amplitude stabilization", "Diode clamp is a simple stabilizer; low-distortion design needs lamp/JFET/AGC review")


def complete(data: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(data)
    result.setdefault("version", "0.1")
    result.setdefault("project", {"name": infer_topology(result)})
    result.setdefault("components", [])
    result.setdefault("nets", [])
    topology = infer_topology(result)
    if topology == "buck_converter_async":
        complete_buck(result)
    elif topology == "wien_bridge_oscillator":
        complete_wien(result)
    elif topology == "opamp_non_inverting_amplifier":
        complete_non_inverting(result)
    else:
        add_assumption(result, "completion skipped", f"Unknown topology {topology!r}; only structural defaults applied")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    data = load_dsl(args.dsl)
    completed = complete(data)
    errors = validate(completed)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    write_text(args.out, json.dumps(completed, indent=2))
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
