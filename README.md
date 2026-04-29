# Circuit Designer

**English** | [中文](README.zh.md)

A structured workflow for generating, reviewing, and verifying electronic circuits from a declarative Circuit DSL.

## What It Does

This tool lets you describe a circuit in a structured JSON/YAML format (the **Circuit DSL**), then generate multiple design artifacts from that single source of truth:

| Output | Purpose | Script |
|--------|---------|--------|
| SVG Schematic | Visual circuit diagram | `render_schemdraw_svg.py`, `render_schematic_svg.py`, `render_intent_svg.py` |
| SPICE Netlist | Analog circuit simulation | `emit_spice.py` |
| Simulation Results | Run ngspice and collect plots | `run_ngspice.py` |
| KiCad Schematic | Open in KiCad EDA | `emit_kicad_sch.py` |
| KiCad PCB | Initial board layout | `emit_kicad_pcb.py` |
| ERC/DRC Checks | Electrical/design rule checks | `run_kicad_checks.py` |

## Quick Start

### 1. Write a Circuit DSL

Circuits are described in JSON or YAML. Here's a minimal example:

```json
{
  "version": "1.0",
  "project": { "name": "rc_lowpass" },
  "components": [
    { "ref": "R1", "type": "resistor", "value": "10k" },
    { "ref": "C1", "type": "capacitor", "value": "100n" },
    { "ref": "V1", "type": "vsource", "value": "5V" }
  ],
  "nets": [
    { "name": "IN", "pins": ["V1.+", "R1.1"] },
    { "name": "OUT", "pins": ["R1.2", "C1.1"] },
    { "name": "GND", "pins": ["V1.-", "C1.2"] }
  ]
}
```

See `examples/` for complete circuits including op-amp amplifiers, 555 timers, buck converters, and Wien bridge oscillators.

### 2. Validate

```bash
python scripts/validate_dsl.py design.json
```

### 3. Generate Outputs

```bash
# SVG schematic (motif-driven for analog circuits)
python scripts/render_schemdraw_svg.py design.json --out build/schematic.svg

# SPICE netlist
python scripts/emit_spice.py design.json --out build/circuit.cir

# Run simulation
python scripts/run_ngspice.py build/circuit.cir --out-dir build/sim

# KiCad project
python scripts/emit_kicad_sch.py design.json --out-dir build/kicad
python scripts/emit_kicad_pcb.py design.json --out-dir build/kicad
```

Or run the full pipeline:

```bash
python scripts/circuit_pipeline.py design.json --out-dir build
```

## Workflow Philosophy

1. **DSL First** — Capture requirements and design intent in the DSL, not in generated files.
2. **Validate Early** — Run `validate_dsl.py` before downstream generation.
3. **Complete Automatically** — Use `complete_circuit.py` to fill common motifs (decoupling, feedback, bypass).
4. **Generate on Demand** — Only produce the outputs you need for the current stage.
5. **Fix the DSL** — When something is wrong, update the DSL and regenerate. Generated files are disposable.

## Project Structure

```
.
├── agents/              # Agent configuration
├── assets/              # KiCad templates, footprint/symbol maps, netclasses
├── examples/            # Example circuits (JSON + rendered SVGs)
├── references/          # Design guides and DSL documentation
│   ├── dsl-schema.md          # DSL specification
│   ├── analog-patterns.md     # Op-amp, filter, oscillator patterns
│   ├── power-design.md        # Regulators, protection, decoupling
│   ├── digital-interfaces.md  # MCU, USB, Ethernet, DDR
│   ├── pcb-layout-rules.md    # Placement and routing constraints
│   ├── kicad-generation.md    # KiCad output workflow
│   ├── simulation-tests.md    # SPICE analyses and pass/fail checks
│   └── examples.md            # Compact usage examples
├── scripts/             # Generation and validation scripts
│   ├── circuitdsl.py          # Shared DSL helpers
│   ├── validate_dsl.py        # Schema validation
│   ├── complete_circuit.py    # Auto-complete common motifs
│   ├── circuit_pipeline.py    # One-shot pipeline runner
│   ├── render_*.py            # SVG renderers (Schemdraw, intent, layout)
│   ├── emit_spice.py          # SPICE netlist export
│   ├── run_ngspice.py         # Simulation runner
│   ├── emit_kicad_sch.py      # KiCad schematic export
│   ├── emit_kicad_pcb.py      # KiCad PCB export
│   ├── run_kicad_checks.py    # ERC/DRC wrapper
│   └── schematic_motifs.py    # Reusable analog schematic motifs
└── SKILL.md             # Detailed skill reference for AI agents
```

## Design References

Before designing, consult the relevant reference:

| Topic | Reference |
|-------|-----------|
| DSL format | `references/dsl-schema.md` |
| Analog circuits (filters, op-amps, oscillators) | `references/analog-patterns.md` |
| Power (regulators, protection, power trees) | `references/power-design.md` |
| Digital (MCU, Linux/SOM, USB, Ethernet) | `references/digital-interfaces.md` |
| PCB placement and routing | `references/pcb-layout-rules.md` |
| KiCad generation workflow | `references/kicad-generation.md` |
| Simulation setup | `references/simulation-tests.md` |

## Requirements

- Python 3.10+
- Optional: PyYAML (for YAML DSL input)
- Optional: ngspice (for running simulations)
- Optional: KiCad 7+ (for ERC/DRC checks and opening schematics/PCBs)

## Safety Notes

- Circuits involving **mains voltage**, **high-current power**, **batteries above SELV limits**, **medical/safety equipment**, **RF**, **DDR**, **PCIe**, **USB 3+**, or **Linux/SoC designs** require explicit review before use.
- Do not invent pinouts, package data, impedance rules, or power sequencing. Use datasheets and vendor reference designs.
- Generated KiCad/PCB files are **scaffolds**, not production-ready designs. Always review layout, thermal, and EMI considerations.

## License

GPL-3.0