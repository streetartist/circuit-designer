# Circuit DSL Schema

Use JSON for maximum portability. YAML is allowed when PyYAML is installed.

Required top-level fields:

- `version`: DSL version string.
- `project.name`: filesystem-safe project name.
- `components`: list of component objects.
- `nets`: list of named nets.

Recommended fields:

- `requirements`: functional, electrical, environmental, and manufacturing constraints.
- `simulation`: SPICE/Lcapy analyses and checks.
- `schematic_intent`: preferred semantic schematic source for motif/template rendering.
- `schematic`: optional layout-aware schematic source for readable SVG generation.
- `pcb`: board, layer stack, netclasses, placement groups, keepouts, and routing constraints.
- `outputs`: requested artifact types.

Component fields:

- `ref`: unique reference designator.
- `type`: normalized type, such as `resistor`, `capacitor`, `inductor`, `opamp`, `vsource`, `diode`, `connector`, `ic`, `regulator`, `crystal`.
- `value`: electrical value where applicable.
- `mpn`: manufacturer part number when known.
- `symbol`: KiCad library identifier when known.
- `footprint`: KiCad footprint identifier when known.
- `pins`: optional logical pin map when physical pins matter.
- `spice`, `spice_line`, `model`: SPICE-specific data.

Net fields:

- `name`: net name. Use `GND` or `0` for ground.
- `pins`: list of `REF.PIN` strings.
- `class`: optional PCB netclass.

Keep pin names stable and explicit. Prefer `R1.1`, `R1.2`, `U1.+`, `U1.-`, `U1.out` for analog examples. For ICs, use real pin names or numbers from the datasheet.

Do not invent package pinouts. If a symbol/footprint/pin mapping is unknown, mark it as unresolved and stop before manufacturing outputs.

Schematic layout fields:

- `schematic.canvas`: `width` and `height` in SVG units.
- `schematic.auto_adjust_wires`: optional boolean, default `true` in `render_schematic_svg.py`, to reroute orthogonal wires around component boxes.
- `schematic.title` and `schematic.subtitle`: display text.
- `schematic.components`: placed symbols with `ref`, `at: [x, y]`, optional `symbol`, `orient`, and `value`.
- `schematic.wires`: explicit orthogonal polylines with `net` and `points`.
- `schematic.junctions`: dot coordinates where wires intentionally connect.
- `schematic.grounds`: ground symbol coordinates.
- `schematic.rails`: supply label boxes.
- `schematic.labels`, `section_labels`, `notes`: display annotations.

For coordinate-based schematics, `scripts/adjust_schematic_layout.py` can rewrite wires with an orthogonal obstacle-avoiding route before SVG rendering. This is intended for readable cleanup when a wire passes through a component body.

Schematic intent fields:

- `schematic_intent.topology`: circuit family, such as `wien_bridge_oscillator`.
- `schematic_intent.flow`: preferred reading direction, normally `left_to_right`.
- `schematic_intent.main_stage`: semantic stage description, such as `non_inverting_opamp`.
- `schematic_intent.motifs`: reusable analog subcircuits such as `wien_bridge`, `feedback_gain`, and `output_load`.

Supported Schemdraw motifs:

- `input_source`: label and wire an input net to an anchor such as `opamp.plus`.
- `wien_bridge`: render series R/C positive-feedback arm plus parallel R/C shunt to ground.
- `feedback_gain`: render a feedback resistor, optional `to_ground` resistor, and optional `clamp_parallel` antiparallel diodes.
- `output_load`: render a load resistor from output to ground.
- `breathing_led_555`: render a 555-based breathing LED circuit with timing RC, control bypass, envelope RC, NPN driver, and LED load.

Use `schematic_intent` when a known motif exists. Prefer the Schemdraw renderer for supported analog motifs because it uses standard circuit symbols. Use coordinate-based `schematic` only as a fallback. Raw `nets` are for electrical connectivity; they are not enough to infer a good schematic layout.

When adding a new motif, keep it local and role-based: define its anchor node names, component roles, preferred side, label policy, and whether it may use long feedback routing. Do not add a generic graph-layout fallback for analog circuits unless the output is clearly marked as a block diagram.
