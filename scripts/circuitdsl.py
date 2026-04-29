#!/usr/bin/env python3
"""Shared helpers for Circuit DSL scripts."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any


class DslError(Exception):
    pass


SI = {
    "f": 1e-15,
    "p": 1e-12,
    "n": 1e-9,
    "u": 1e-6,
    "µ": 1e-6,
    "m": 1e-3,
    "": 1.0,
    "k": 1e3,
    "K": 1e3,
    "meg": 1e6,
    "Meg": 1e6,
    "M": 1e6,
    "g": 1e9,
    "G": 1e9,
}


def load_dsl(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except Exception as exc:
            raise DslError("YAML input requires PyYAML; use JSON or install pyyaml") from exc
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise DslError("Top-level DSL value must be an object")
    return data


def write_text(path: str | Path, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def component_map(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    comps = data.get("components", [])
    return {c.get("ref"): c for c in comps if isinstance(c, dict) and c.get("ref")}


def net_map(data: dict[str, Any]) -> dict[str, list[str]]:
    nets: dict[str, list[str]] = {}
    for net in data.get("nets", []):
        if isinstance(net, dict):
            name = str(net.get("name", ""))
            pins = [str(pin) for pin in net.get("pins", [])]
            if name:
                nets[name] = pins
    return nets


def pin_to_net(data: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for name, pins in net_map(data).items():
        for pin in pins:
            out[pin] = name
    return out


def normalize_spice_node(name: str) -> str:
    if name.upper() in {"GND", "0"}:
        return "0"
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def parse_number(value: Any) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip()
    match = re.fullmatch(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+))(?:\s*([A-Za-zµ]+))?", s)
    if not match:
        raise DslError(f"Cannot parse numeric value: {value!r}")
    number = float(match.group(1))
    suffix = match.group(2) or ""
    unit_prefix = ""
    for candidate in ("meg", "Meg"):
        if suffix.startswith(candidate):
            unit_prefix = candidate
            break
    if not unit_prefix and suffix:
        unit_prefix = suffix[0]
    if unit_prefix not in SI:
        raise DslError(f"Unknown SI prefix in value: {value!r}")
    result = number * SI[unit_prefix]
    if math.isnan(result) or math.isinf(result):
        raise DslError(f"Invalid numeric value: {value!r}")
    return result


def spice_value(value: Any) -> str:
    if isinstance(value, (int, float)):
        return f"{value:g}"
    return str(value).replace("µ", "u").replace(" ", "")


def validate(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if str(data.get("version", "")).strip() == "":
        errors.append("version is required")
    project = data.get("project")
    if not isinstance(project, dict) or not project.get("name"):
        errors.append("project.name is required")
    comps = data.get("components")
    if not isinstance(comps, list) or not comps:
        errors.append("components must be a non-empty list")
        comps = []
    refs: set[str] = set()
    for i, comp in enumerate(comps):
        if not isinstance(comp, dict):
            errors.append(f"components[{i}] must be an object")
            continue
        ref = str(comp.get("ref", "")).strip()
        ctype = str(comp.get("type", "")).strip()
        if not ref:
            errors.append(f"components[{i}].ref is required")
        elif ref in refs:
            errors.append(f"duplicate component ref: {ref}")
        else:
            refs.add(ref)
        if not ctype:
            errors.append(f"components[{i}].type is required")
        if ctype in {"resistor", "capacitor", "inductor"} and "value" not in comp:
            errors.append(f"{ref or 'component'} requires value")
    nets = data.get("nets")
    if not isinstance(nets, list) or not nets:
        errors.append("nets must be a non-empty list")
        nets = []
    net_names: set[str] = set()
    pin_seen: dict[str, str] = {}
    for i, net in enumerate(nets):
        if not isinstance(net, dict):
            errors.append(f"nets[{i}] must be an object")
            continue
        name = str(net.get("name", "")).strip()
        pins = net.get("pins", [])
        if not name:
            errors.append(f"nets[{i}].name is required")
        elif name in net_names:
            errors.append(f"duplicate net name: {name}")
        else:
            net_names.add(name)
        if not isinstance(pins, list) or len(pins) < 1:
            errors.append(f"net {name or i} must contain at least one pin")
            continue
        for pin in pins:
            pin_name = str(pin)
            if "." not in pin_name:
                errors.append(f"pin {pin_name!r} must use REF.PIN format")
                continue
            ref = pin_name.split(".", 1)[0]
            if ref not in refs:
                errors.append(f"pin {pin_name!r} references unknown component {ref!r}")
            if pin_name in pin_seen:
                errors.append(f"pin {pin_name!r} appears on both {pin_seen[pin_name]} and {name}")
            pin_seen[pin_name] = name
    if not any(n.upper() in {"GND", "0"} for n in net_names):
        errors.append("a ground net named GND or 0 is required for simulation/checking")
    return errors


def main_validate(path: str) -> int:
    try:
        data = load_dsl(path)
        errors = validate(data)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("OK: Circuit DSL is structurally valid")
    return 0
