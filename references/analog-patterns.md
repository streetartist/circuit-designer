# Analog Patterns

For simple analog requests, produce in this order:

1. Requirements and assumptions.
2. Circuit DSL.
3. SVG overview.
4. SPICE netlist.
5. Simulation command and expected checks.

Oscillators:

- Wien bridge oscillator: verify oscillation condition, amplitude stabilization method, supply headroom, startup margin, and output clipping.
- RC phase-shift oscillator: verify loop gain and frequency tolerance.
- Crystal oscillator: require crystal parameters and load capacitance.

Op-amp circuits:

- Check input common-mode range, output swing, gain-bandwidth, slew rate, supply rails, bias currents, and load.
- For single-supply designs, create a reference midpoint and AC-couple where appropriate.

Filters:

- Specify topology, cutoff, passband/stopband, source/load impedance, component tolerances, and op-amp limits.
- Use AC analysis for gain and phase.

SPICE caveats:

- Ideal op-amp sources are useful for early checks but not final verification.
- Prefer vendor models for production decisions.
- Include an operating point check before transient or AC when debugging.
