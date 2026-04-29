# Digital Interfaces

For MCU or Linux/SOM boards, build a system design before schematic generation:

- Power tree and sequencing.
- Clocks and crystals.
- Reset, boot straps, debug headers.
- Storage and boot media.
- USB, Ethernet, display, camera, audio, GPIO, and expansion connectors.
- ESD protection on external connectors.

Linux/SoC carrier board rules:

- Prefer a vendor SOM or reference design unless the user provides full SoC documentation.
- Do not invent DDR routing, PMIC sequencing, or boot strap values.
- Treat USB 3, PCIe, HDMI, MIPI, RGMII, and DDR as constrained high-speed interfaces requiring impedance, length, skew, return path, and stackup data.
- Generate per-sheet DSL modules and review each sheet independently.
