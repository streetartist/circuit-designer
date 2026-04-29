# KiCad Generation

Use KiCad outputs in tiers:

1. Text scaffold: labels and component list for review.
2. Schematic with real symbols once all `symbol` and pin mappings are known.
3. PCB scaffold with board outline, review labels, footprints when resolved, netclasses, and placement constraints.
4. Routed PCB after DRC and review.

Use `kicad-cli` when installed:

```bash
kicad-cli sch erc --output erc.rpt project.kicad_sch
kicad-cli pcb drc --output drc.rpt project.kicad_pcb
kicad-cli sch export svg --output svg project.kicad_sch
```

The included `emit_kicad_sch.py` creates an inspection scaffold, not a final symbol-accurate schematic. `emit_kicad_pcb.py` creates an initial board outline and layout review scaffold. Upgrade either only when the DSL contains reliable KiCad symbols, footprints, and pin mappings.
