# Examples

Minimal RC low-pass JSON:

```json
{
  "version": "0.1",
  "project": {"name": "rc_lowpass"},
  "components": [
    {"ref": "V1", "type": "vsource", "spice": "AC 1"},
    {"ref": "R1", "type": "resistor", "value": "1k"},
    {"ref": "C1", "type": "capacitor", "value": "100n"}
  ],
  "nets": [
    {"name": "IN", "pins": ["V1.+", "R1.1"]},
    {"name": "OUT", "pins": ["R1.2", "C1.1"]},
    {"name": "GND", "pins": ["V1.-", "C1.2"]}
  ],
  "simulation": [{"type": "ac", "points": 100, "start": 1, "stop": "1Meg"}],
  "outputs": ["svg", "spice"]
}
```

Run:

```bash
python scripts/validate_dsl.py rc_lowpass.json
python scripts/render_svg.py rc_lowpass.json --out build/rc_lowpass.svg
python scripts/emit_spice.py rc_lowpass.json --out build/rc_lowpass.cir
```
