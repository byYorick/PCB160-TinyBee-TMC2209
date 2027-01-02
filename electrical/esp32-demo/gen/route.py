#!/usr/bin/env python3
"""Route every ESP32 demo net. Nets come from the pads. F.Cu carries the routes;
short B.Cu hops jump the few F.Cu crossings. GND also has a B.Cu plane."""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path("/home/georgiy/git/kicad-skills/skills/kicad-pcb-workflow/scripts")
sys.path.insert(0, str(SKILL))
from kicad_sexpr import Board  # noqa: E402

VIA_SIZE = 0.8
VIA_DRILL = 0.4


def main() -> None:
    pcb = Path(sys.argv[1])
    b = Board.load(str(pcb))

    def pad(ref: str, num: str):
        return b.footprint(ref).pad_position(num)

    def net(ref: str, num: str) -> str:
        name = b.footprint(ref).pad_net(num)
        if not name:
            raise SystemExit("no net on %s.%s" % (ref, num))
        return name

    def track(layer: str, width: float, *pts, ref: str, pad_num: str) -> None:
        b.track(pts, width, layer, net(ref, pad_num))

    def via_on(x: float, y: float, ref: str, pad_num: str) -> None:
        b.via((x, y), VIA_SIZE, VIA_DRILL, net(ref, pad_num))

    def hop(width: float, start, end, ref: str, pad_num: str) -> None:
        """F.Cu to start via, B.Cu across, F.Cu from end via. start/end are (x, y)."""
        via_on(start[0], start[1], ref, pad_num)
        track("B.Cu", width, start, end, ref=ref, pad_num=pad_num)
        via_on(end[0], end[1], ref, pad_num)

    # ----- +3V3 on F.Cu -----
    track("F.Cu", 0.5, pad("J1", "1"), (18.0, 58.0), pad("C1", "1"), ref="J1", pad_num="1")
    track("F.Cu", 0.5, (18.0, 58.0), (18.0, 64.0), pad("C2", "1"), ref="C2", pad_num="1")
    track("F.Cu", 0.4, (18.0, 64.0), (18.0, 70.0), pad("R1", "1"), ref="R1", pad_num="1")
    track("F.Cu", 0.5, (18.0, 70.0), (18.0, 86.0), (32.0, 86.0), ref="J1", pad_num="1")
    track("F.Cu", 0.5, pad("U1", "2"), (32.0, pad("U1", "2")[1]), (32.0, 78.8), ref="U1", pad_num="2")
    # Right-hand +3V3 stays above the bottom GND bus and left of UART verticals.
    track("F.Cu", 0.5, (32.0, 52.0), (pad("R2", "1")[0], 52.0), pad("R2", "1"), ref="R2", pad_num="1")
    track("F.Cu", 0.5, (pad("R2", "1")[0], 52.0), (99.2, 52.0), (99.2, 76.0), pad("J2", "1"), ref="J2", pad_num="1")
    hop(0.5, (32.0, 78.8), (32.0, 81.2), "U1", "2")
    track("F.Cu", 0.5, (32.0, 81.2), (32.0, 82.8), ref="U1", pad_num="2")
    hop(0.5, (32.0, 82.8), (32.0, 85.2), "U1", "2")
    track("F.Cu", 0.5, (32.0, 85.2), (32.0, 86.0), ref="U1", pad_num="2")

    # ----- EN -----
    track("F.Cu", 0.25, pad("U1", "3"), (34.0, pad("U1", "3")[1]), (34.0, 50.8), ref="U1", pad_num="3")
    hop(0.25, (34.0, 50.8), (34.0, 53.2), "U1", "3")
    track("F.Cu", 0.25, (34.0, 53.2), (34.0, 78.8), ref="U1", pad_num="3")
    hop(0.25, (34.0, 78.8), (34.0, 81.2), "U1", "3")
    track("F.Cu", 0.25, (34.0, 81.2), (34.0, 82.0), (33.2, 82.0), ref="U1", pad_num="3")
    hop(0.25, (33.2, 82.0), (30.8, 82.0), "U1", "3")
    track("F.Cu", 0.25, (30.8, 82.0), (19.2, 82.0), ref="C3", pad_num="1")
    hop(0.25, (19.2, 82.0), (16.8, 82.0), "C3", "1")
    track("F.Cu", 0.25, (16.8, 82.0), (4.0, 82.0), (4.0, 76.0), (5.8, 76.0), ref="SW1", pad_num="1")
    hop(0.25, (5.8, 76.0), (9.2, 76.0), "SW1", "1")
    track("F.Cu", 0.25, (9.2, 76.0), pad("SW1", "1"), ref="SW1", pad_num="1")
    track("F.Cu", 0.25, (19.2, 82.0), (21.05, 82.0), pad("C3", "1"), ref="C3", pad_num="1")
    track("F.Cu", 0.25, pad("R1", "2"), (pad("R1", "2")[0], 67.5), (19.2, 67.5), ref="R1", pad_num="2")
    hop(0.25, (19.2, 67.5), (16.8, 67.5), "R1", "2")
    track("F.Cu", 0.25, (16.8, 67.5), (15.0, 67.5), (15.0, 76.8), ref="R1", pad_num="2")
    hop(0.25, (15.0, 76.8), (15.0, 79.2), "R1", "2")
    track("F.Cu", 0.25, (15.0, 79.2), (15.0, 82.0), ref="R1", pad_num="2")

    # ----- IO0 above the R2 body, then into pad 2 -----
    track("F.Cu", 0.25, pad("U1", "25"), (pad("U1", "25")[0], 49.5), (84.5, 49.5), ref="U1", pad_num="25")
    hop(0.25, (84.5, 49.5), (84.5, 56.0), "U1", "25")
    track("F.Cu", 0.25, (84.5, 56.0), (84.5, 58.0), pad("R2", "2"), ref="U1", pad_num="25")
    track("F.Cu", 0.25, pad("R2", "2"), pad("SW2", "1"), ref="R2", pad_num="2")

    # ----- IO2 hops under +3V3 / IO0 on B.Cu -----
    track("F.Cu", 0.25, pad("U1", "24"), (pad("U1", "24")[0], 50.5), ref="U1", pad_num="24")
    hop(0.25, (pad("U1", "24")[0], 50.5), (pad("U1", "24")[0], 56.0), "U1", "24")
    track("F.Cu", 0.25, (pad("U1", "24")[0], 56.0), (pad("U1", "24")[0], 66.0), pad("R3", "1"), ref="U1", pad_num="24")

    # ----- LED_A -----
    track("F.Cu", 0.25, pad("R3", "2"), (pad("R3", "2")[0], 72.0), (96.5, 72.0), (96.5, 66.0), pad("D1", "2"), ref="R3", pad_num="2")

    # ----- UART -----
    track("F.Cu", 0.25, pad("U1", "35"), (102.0, pad("U1", "35")[1]), (102.0, pad("J2", "2")[1]), pad("J2", "2"), ref="U1", pad_num="35")
    track("F.Cu", 0.25, pad("U1", "34"), (61.5, pad("U1", "34")[1]), (61.5, 36.5), (100.8, 36.5), ref="U1", pad_num="34")
    hop(0.25, (100.8, 36.5), (103.2, 36.5), "U1", "34")
    track("F.Cu", 0.25, (103.2, 36.5), (104.0, 36.5), (104.0, pad("J2", "3")[1]), pad("J2", "3"), ref="U1", pad_num="34")

    # ----- GND tree on F.Cu -----
    g = 0.4
    track("F.Cu", g, pad("C1", "2"), (26.5, 58.0), ref="C1", pad_num="2")
    track("F.Cu", g, pad("C2", "2"), (26.5, 64.0), ref="C2", pad_num="2")
    track("F.Cu", g, pad("C3", "2"), (26.5, 76.0), ref="C3", pad_num="2")
    track("F.Cu", g, (26.5, 52.5), (26.5, 80.0), (36.5, 80.0), (36.5, 84.0), (26.5, 84.0), ref="C1", pad_num="2")
    track("F.Cu", g, pad("SW1", "2"), (pad("SW1", "2")[0], 78.0), (16.2, 78.0), ref="SW1", pad_num="2")
    hop(g, (16.2, 78.0), (23.5, 78.0), "SW1", "2")
    track("F.Cu", g, (23.5, 78.0), (26.5, 78.0), ref="SW1", pad_num="2")
    track("F.Cu", g, pad("J1", "2"), (7.5, pad("J1", "2")[1]), (7.5, 78.0), (pad("SW1", "2")[0], 78.0), ref="J1", pad_num="2")

    track("F.Cu", g, pad("U1", "1"), (28.0, pad("U1", "1")[1]), (28.0, 80.0), (26.5, 80.0), ref="U1", pad_num="1")
    track("F.Cu", g, pad("U1", "15"), (pad("U1", "15")[0], 48.5), (36.0, 48.5), ref="U1", pad_num="15")
    # U1.15 to the left GND: hop under the +3V3 and EN drops.
    hop(g, (36.0, 48.5), (28.0, 48.5), "U1", "15")
    track("F.Cu", g, (28.0, 48.5), (28.0, 52.5), (26.5, 52.5), ref="U1", pad_num="15")

    track("F.Cu", g, (47.795, 37.09), (42.8, 37.09), (42.8, 48.5), (pad("U1", "15")[0], 48.5), ref="U1", pad_num="39")
    track("F.Cu", g, (47.795, 35.565), (50.845, 35.565), ref="U1", pad_num="39")
    track("F.Cu", g, (47.795, 38.615), (50.845, 38.615), ref="U1", pad_num="39")
    track("F.Cu", g, (49.32, 35.565), (49.32, 38.615), ref="U1", pad_num="39")

    track("F.Cu", g, pad("U1", "38"), (107.0, pad("U1", "38")[1]), (107.0, 84.0), ref="U1", pad_num="38")
    track("F.Cu", g, pad("SW2", "2"), (97.0, 58.0), ref="SW2", pad_num="2")
    hop(g, (97.0, 58.0), (105.6, 58.0), "SW2", "2")
    track("F.Cu", g, (105.6, 58.0), (107.0, 58.0), ref="SW2", pad_num="2")
    track("F.Cu", g, pad("D1", "1"), (pad("D1", "1")[0], 68.0), ref="D1", pad_num="1")
    hop(g, (pad("D1", "1")[0], 68.0), (88.0, 74.5), "D1", "1")
    track("F.Cu", g, (88.0, 74.5), (88.0, pad("J2", "4")[1]), pad("J2", "4"), ref="D1", pad_num="1")
    track("F.Cu", g, pad("J2", "4"), (107.0, pad("J2", "4")[1]), ref="J2", pad_num="4")
    track("F.Cu", g, (26.5, 84.0), (88.0, 84.0), ref="C1", pad_num="2")
    # Right GND to the bottom bus: hop under +3V3 at x=98 and UART.
    hop(g, (88.0, 84.0), (107.0, 84.0), "J2", "4")

    for x, y, ref, num in (
        (7.5, 70.0, "J1", "2"),
        (26.5, 58.0, "C1", "2"),
        (26.5, 64.0, "C2", "2"),
        (26.5, 76.0, "C3", "2"),
        (12.5, 78.0, "SW1", "2"),
        (28.0, 40.0, "U1", "1"),
        (42.8, 45.0, "U1", "39"),
        (107.0, 40.0, "U1", "38"),
        (107.0, 70.0, "SW2", "2"),
        (88.0, 80.0, "D1", "1"),
        (40.0, 84.0, "C3", "2"),
        (60.0, 84.0, "U1", "15"),
        (80.0, 84.0, "J2", "4"),
    ):
        via_on(x, y, ref, num)

    b.zone(
        net("J1", "2"),
        "B.Cu",
        [(0.6, 0.6), (109.4, 0.6), (109.4, 87.4), (0.6, 87.4)],
        name="GND_B",
        clearance=0.25,
        min_thickness=0.2,
        connect_pads=None,
        thermal_gap=0.3,
        thermal_bridge_width=0.4,
    )
    b.save(str(pcb))
    print("routed %s: %d tracks, %d vias" % (pcb, len(list(b.items("segment"))), len(list(b.items("via")))))


if __name__ == "__main__":
    main()
