#!/usr/bin/env python3
"""Rebuild the ESP32 demo PCB from the existing schematic. Does not rewrite the schematic."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path("/home/georgiy/git/kicad-skills/skills/kicad-pcb-workflow/scripts")
PROJECT = "esp32-demo"


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def main() -> None:
    sch = ROOT / f"{PROJECT}.kicad_sch"
    pcb = ROOT / f"{PROJECT}.kicad_pcb"
    net = ROOT / "reports" / f"{PROJECT}.xml"
    net.parent.mkdir(exist_ok=True)
    run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(net), str(sch)])
    run(
        [
            sys.executable,
            str(SKILL / "new_board.py"),
            str(net),
            str(pcb),
            "--layers",
            "2",
            "--outline",
            "110x88",
            "--origin",
            "0,0",
            "--placement",
            str(ROOT / "gen" / "place.json"),
            "--project-dir",
            str(ROOT),
            "--previous",
            "none",
        ]
    )
    run([sys.executable, str(ROOT / "gen" / "route.py"), str(pcb)])
    for _ in range(2):
        subprocess.run(
            [
                "kicad-cli",
                "pcb",
                "drc",
                "--refill-zones",
                "--save-board",
                "--schematic-parity",
                "--severity-all",
                str(pcb),
            ],
            check=False,
        )


if __name__ == "__main__":
    main()
