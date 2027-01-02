# ESP32 demo

Simple KiCad 10 project used to confirm schematic capture, PCB routing, ERC, and DRC on this machine.

- Project: `esp32-demo.kicad_pro`
- Schematic: `esp32-demo.kicad_sch`
- Board: `esp32-demo.kicad_pcb`
- Rebuild the PCB from the existing schematic: `python3 gen/rebuild_pcb.py`

The schematic is left unchanged by the PCB rebuild. `gen/rebuild_pcb.py` places library footprints with `new_board.py`, then `gen/route.py` writes copper tracks for every net.

Checks:

```bash
kicad-cli sch erc --severity-all --exit-code-violations esp32-demo.kicad_sch
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones --exit-code-violations esp32-demo.kicad_pcb
kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations esp32-demo.kicad_pcb
```

ERC is clean. DRC with schematic parity is clean, including 0 unconnected items, both with and without zone refill. GND is tied with tracks as well as the B.Cu pour.

Copper plots that show the traces:

- `preview/pcb-fcu.png`
- `preview/pcb-bcu.png`
- `preview/pcb-top.png`
- `preview/pcb-bottom.png`
