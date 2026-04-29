# Completion Rules

Use completion before rendering or exporting when a user provides an incomplete circuit DSL.

Supported topology completions:

- `opamp_non_inverting_amplifier`: add/check op-amp, input, feedback resistor, resistor to ground, load, supply rail nets, and schematic motifs.
- `wien_bridge_oscillator`: add/check op-amp, Wien bridge R/C arms, gain feedback, diode amplitude clamp, load, rail nets, and motifs.
- `buck_converter_async`: add/check input source, switch, freewheel diode, inductor, output capacitor, load, key nets, diode model, and motif.

Completion must record assumptions in `assumptions`. Treat added values as review-required defaults unless the user supplied explicit values.

Do not silently complete high-risk circuits into production designs. For power converters, completion creates a topology drawing and starting DSL only; real controller selection, compensation, current limit, thermal design, layout, and transient simulation need review.
