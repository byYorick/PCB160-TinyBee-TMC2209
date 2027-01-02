#!/usr/bin/env python3
"""Build a simple ESP32-WROOM-32 KiCad 10 demo: schematic + routed PCB."""
from __future__ import annotations

import os
import sys
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_GEN = Path("/home/georgiy/project/cnc/.cursor/skills/kicad-schematic-generator/gen")
sys.path.insert(0, str(SKILL_GEN))

import kigen  # noqa: E402
from kigen import Flow, Project, Sheet, load_lib  # noqa: E402

PROJECT = "esp32-demo"
FP = {
    "U": "RF_Module:ESP32-WROOM-32",
    "R0805": "Resistor_SMD:R_0805_2012Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric",
    "LED": "LED_SMD:LED_0805_2012Metric",
    "SW": "Button_Switch_SMD:SW_SPST_B3U-1000P",
    "J2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    "J4": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
}


def uid() -> str:
    return str(uuid.uuid4())


def build_schematic() -> Path:
    kigen.PROJECT = PROJECT
    kigen.DATE = "2027-01-02"
    kigen.COMPANY = "PCB160 demo"

    U = load_lib("RF_Module", "ESP32-WROOM-32")
    R = load_lib("Device", "R")
    C = load_lib("Device", "C")
    LED = load_lib("Device", "LED")
    SW = load_lib("Switch", "SW_Push")
    J2 = load_lib("Connector_Generic", "Conn_01x02")
    J4 = load_lib("Connector_Generic", "Conn_01x04")
    FLAG = load_lib("power", "PWR_FLAG")
    PWR = load_lib("power", "+3V3")
    GND = load_lib("power", "GND")

    sh = Sheet("ESP32", "esp32-demo.kicad_sch", "ESP32-WROOM-32 demo")
    fl = Flow(sh, 15, 20, 380)
    fl.section(
        "ESP32 demo",
        "3V3 header, EN/BOOT, UART, LED on IO2. Unused module pins marked NC.",
    )

    used = {
        "1": "GND",
        "2": "+3V3",
        "3": "EN",
        "15": "GND",
        "24": "IO2",
        "25": "IO0",
        "34": "RXD0",
        "35": "TXD0",
        "38": "GND",
        "39": "GND",
    }
    conns = {p.num: used.get(p.num, "NC") for p in U.pins}
    fl.add(U, "U1", "ESP32-WROOM-32", conns, footprint=FP["U"])

    fl.newrow()
    fl.add(J2, "J1", "PWR", {"1": "+3V3", "2": "GND"}, footprint=FP["J2"])
    fl.add(C, "C1", "10uF", {"1": "+3V3", "2": "GND"}, rot=90, footprint=FP["C1206"])
    fl.add(C, "C2", "100nF", {"1": "+3V3", "2": "GND"}, rot=90, footprint=FP["C0805"])
    fl.add(PWR, "#PWR01", "+3V3", {"1": "+3V3"})
    fl.add(GND, "#PWR02", "GND", {"1": "GND"})
    fl.add(FLAG, "#FLG01", "PWR_FLAG", {"1": "+3V3"})
    fl.add(FLAG, "#FLG02", "PWR_FLAG", {"1": "GND"})

    fl.newrow()
    fl.add(R, "R1", "10k", {"1": "+3V3", "2": "EN"}, rot=90, footprint=FP["R0805"])
    fl.add(C, "C3", "1uF", {"1": "EN", "2": "GND"}, rot=90, footprint=FP["C0805"])
    fl.add(SW, "SW1", "RESET", {"1": "EN", "2": "GND"}, footprint=FP["SW"])
    fl.add(R, "R2", "10k", {"1": "+3V3", "2": "IO0"}, rot=90, footprint=FP["R0805"])
    fl.add(SW, "SW2", "BOOT", {"1": "IO0", "2": "GND"}, footprint=FP["SW"])

    fl.newrow()
    fl.add(R, "R3", "330R", {"1": "IO2", "2": "LED_A"}, rot=90, footprint=FP["R0805"])
    fl.add(LED, "D1", "LED", {"1": "GND", "2": "LED_A"}, rot=90, footprint=FP["LED"])
    fl.add(
        J4,
        "J2",
        "UART",
        {"1": "+3V3", "2": "TXD0", "3": "RXD0", "4": "GND"},
        footprint=FP["J4"],
    )

    # Power symbols create global +3V3/GND nets. Use global labels for every
    # net so local labels do not collide with those power names.
    body = sh.render(set(sh.nets_here), sh.uuid, 1, PROJECT)
    # kigen emits a hierarchical instance path; flatten it for a one-sheet project.
    body = body.replace(
        f'(path "/{sh.uuid}/{sh.uuid}"',
        f'(path "/{sh.uuid}"',
    )
    sch = ROOT / f"{PROJECT}.kicad_sch"
    sch.write_text(body + "\n", encoding="utf-8")

    (ROOT / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "KiCad")(type "Table")'
        '(uri "/usr/share/kicad/template/sym-lib-table")(options "")(descr "KiCad"))\n)\n',
        encoding="utf-8",
    )
    (ROOT / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "KiCad")(type "Table")'
        '(uri "/usr/share/kicad/template/fp-lib-table")(options "")(descr "KiCad"))\n)\n',
        encoding="utf-8",
    )
    return sch


def find_block(text: str, start: int) -> str:
    depth = 0
    in_str = False
    i = start
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        i += 1
    raise ValueError("unbalanced s-expression")


def schematic_uuids(sch_path: Path) -> dict[str, str]:
    text = sch_path.read_text(encoding="utf-8")
    out = {}
    idx = 0
    while True:
        i = text.find("\n\t(symbol\n", idx)
        if i < 0:
            break
        block = find_block(text, i + 1)
        um = __import__("re").search(r'\(uuid "([^"]+)"\)', block)
        rm = __import__("re").search(r'\(property "Reference" "([^"]+)"', block)
        if um and rm:
            out[rm.group(1)] = um.group(1)
        idx = i + 1
    return out


def instantiate_footprint(
    fp_id: str,
    ref: str,
    value: str,
    x: float,
    y: float,
    rot: float,
    pad_nets: dict[tuple[str, str], str],
    sch_uuid: str,
) -> tuple[str, dict[str, tuple[float, float]]]:
    lib, name = fp_id.split(":", 1)
    raw = Path(f"/usr/share/kicad/footprints/{lib}.pretty/{name}.kicad_mod").read_text(
        encoding="utf-8"
    )
    text = raw
    text = text.replace(f'(footprint "{name}"', f'(footprint "{fp_id}"', 1)
    text = text.replace('(property "Reference" "REF**"', f'(property "Reference" "{ref}"', 1)
    text = text.replace(f'(property "Value" "{name}"', f'(property "Value" "{value}"', 1)

    import re

    # Identical library footprints reuse UUIDs; uniquify them per instance.
    def new_uuid(_m):
        return f'(uuid "{uid()}")'

    if ref != "U1":
        text = re.sub(r'\(uuid "[^"]+"\)', new_uuid, text)

    # Insert placement after layer line.
    text = text.replace(
        '(layer "F.Cu")',
        f'(layer "F.Cu")\n\t(uuid "{uid()}")\n\t(at {x:.4f} {y:.4f} {rot:.0f})',
        1,
    )

    pads_xy: dict[str, tuple[float, float]] = {}
    out_lines = []
    i = 0
    src = text
    while True:
        j = src.find('(pad "', i)
        if j < 0:
            out_lines.append(src[i:])
            break
        out_lines.append(src[i:j])
        block = find_block(src, j)
        num = re.search(r'\(pad "([^"]+)"', block).group(1)
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block)
        lx, ly = float(at.group(1)), float(at.group(2))
        # rot 0 only in this demo
        pads_xy[num] = (x + lx, y + ly)
        net = pad_nets.get((ref, num))
        if net and '(net "' not in block:
            block = block.replace("\n\t\t(uuid ", f'\n\t\t(net "{net}")\n\t\t(uuid ', 1)
            if '(net "' not in block:
                block = block[:-1] + f'\n\t\t(net "{net}")\n\t)'
        out_lines.append(block)
        i = j + len(find_block(src, j))
    text = "".join(out_lines)

    if '(path "' not in text:
        text = text.rstrip()
        if text.endswith(")"):
            text = (
                text[:-1]
                + f'\t(path "/{sch_uuid}")\n\t(sheetname "/")\n\t(sheetfile "{PROJECT}.kicad_sch")\n)\n'
            )
    return text, pads_xy


def build_pcb(net_xml: Path) -> Path:
    import re

    pcb_path = ROOT / f"{PROJECT}.kicad_pcb"
    tree = ET.parse(net_xml)
    pad_nets: dict[tuple[str, str], str] = {}
    footprints_needed = {}
    values = {}
    net_names = []
    for comp in tree.findall("./components/comp"):
        ref = comp.get("ref")
        footprints_needed[ref] = (comp.findtext("footprint") or "").strip()
        values[ref] = (comp.findtext("value") or ref).strip()
    for net in tree.findall("./nets/net"):
        raw = net.get("name") or ""
        name = raw.replace("/", "{slash}") if raw.startswith("unconnected-") else raw.lstrip("/")
        net_names.append(name)
        for node in net.findall("node"):
            pad_nets[(node.get("ref"), node.get("pin"))] = name

    # U1 courtyard includes a 48 mm antenna keep-out toward -Y.
    placement = {
        "U1": (50.0, 38.0, 0),
        "J1": (12.0, 58.0, 0),
        "C1": (22.0, 58.0, 0),
        "C2": (22.0, 64.0, 0),
        "R1": (22.0, 70.0, 0),
        "C3": (22.0, 76.0, 0),
        "SW1": (12.0, 76.0, 0),
        "R2": (82.0, 58.0, 0),
        "SW2": (94.0, 58.0, 0),
        "R3": (82.0, 66.0, 0),
        "D1": (94.0, 66.0, 0),
        "J2": (94.0, 76.0, 0),
    }

    sch_uuids = schematic_uuids(ROOT / f"{PROJECT}.kicad_sch")
    fp_blocks = []
    pads = {}
    for ref, fp_id in footprints_needed.items():
        if not fp_id or ref not in placement:
            continue
        x, y, rot = placement[ref]
        block, pads_xy = instantiate_footprint(
            fp_id, ref, values.get(ref, ref), x, y, rot, pad_nets, sch_uuids[ref]
        )
        fp_blocks.append(block)
        for num, xy in pads_xy.items():
            pads[(ref, num)] = xy

    def pad_xy(ref, num):
        return pads[(ref, str(num))]

    tracks = []

    def add_track(x1, y1, x2, y2, net, width=0.25, layer="F.Cu"):
        if abs(x1 - x2) < 0.01 and abs(y1 - y2) < 0.01:
            return
        tracks.append(
            "\t(segment\n"
            f"\t\t(start {x1:.4f} {y1:.4f})\n"
            f"\t\t(end {x2:.4f} {y2:.4f})\n"
            f"\t\t(width {width})\n"
            f'\t\t(layer "{layer}")\n'
            f'\t\t(net "{net}")\n'
            f'\t\t(uuid "{uid()}")\n'
            "\t)"
        )

    def add_via(x, y, net):
        tracks.append(
            "\t(via\n"
            f"\t\t(at {x:.4f} {y:.4f})\n"
            "\t\t(size 0.9)\n"
            "\t\t(drill 0.4)\n"
            '\t\t(layers "F.Cu" "B.Cu")\n'
            f'\t\t(net "{net}")\n'
            f'\t\t(uuid "{uid()}")\n'
            "\t)"
        )

    def route_poly(points, net, width=0.25, layer="B.Cu"):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            add_track(x1, y1, x2, y2, net, width, layer)

    def escape(ref, num, dx, dy, net):
        x, y = pad_xy(ref, num)
        add_track(x, y, x + dx, y + dy, net, 0.3, "F.Cu")
        add_via(x + dx, y + dy, net)
        return (x + dx, y + dy)

    # Short F.Cu stubs to vias, then B.Cu corridors. GND is poured on F.Cu.
    p = pad_xy
    v = {}
    v["J1_3V3"] = escape("J1", 1, -2.0, 0.0, "+3V3")
    v["C1_3V3"] = escape("C1", 1, -1.8, 0.0, "+3V3")
    v["C2_3V3"] = escape("C2", 1, -1.8, 0.0, "+3V3")
    v["R1_3V3"] = escape("R1", 1, -1.8, 0.0, "+3V3")
    v["U1_3V3"] = escape("U1", 2, -2.0, 0.0, "+3V3")
    v["R2_3V3"] = escape("R2", 1, -1.8, 0.0, "+3V3")
    v["J2_3V3"] = escape("J2", 1, -2.0, 0.0, "+3V3")
    route_poly([v["U1_3V3"], (32.0, v["U1_3V3"][1]), (32.0, 66.0), (6.0, 66.0), (6.0, v["J1_3V3"][1]), v["J1_3V3"]], "+3V3", 0.5)
    route_poly([v["C1_3V3"], (6.0, v["C1_3V3"][1])], "+3V3", 0.5)
    route_poly([v["C2_3V3"], (6.0, v["C2_3V3"][1])], "+3V3", 0.4)
    route_poly([v["R1_3V3"], (6.0, v["R1_3V3"][1]), (6.0, 66.0)], "+3V3", 0.4)
    route_poly([v["U1_3V3"], (44.0, v["U1_3V3"][1]), (44.0, 80.0), (83.0, 80.0), (83.0, 55.0), (v["R2_3V3"][0], 55.0), v["R2_3V3"]], "+3V3", 0.4)
    route_poly([v["R2_3V3"], (v["R2_3V3"][0], 55.0), (83.0, 55.0), (83.0, 84.0), (v["J2_3V3"][0], 84.0), v["J2_3V3"]], "+3V3", 0.4)

    v["R1_EN"] = escape("R1", 2, 1.8, 0.0, "EN")
    v["C3_EN"] = escape("C3", 1, -1.8, 0.0, "EN")
    v["SW1_EN"] = escape("SW1", 1, 0.0, 2.0, "EN")
    v["U1_EN"] = escape("U1", 3, -2.0, 0.0, "EN")
    route_poly([v["U1_EN"], (36.0, v["U1_EN"][1]), (36.0, 87.0), (v["SW1_EN"][0], 87.0), v["SW1_EN"]], "EN", 0.25)
    route_poly([v["R1_EN"], (v["R1_EN"][0], 87.0)], "EN", 0.25)
    route_poly([v["C3_EN"], (v["C3_EN"][0], 87.0)], "EN", 0.25)

    v["R2_IO0"] = escape("R2", 2, 1.8, 0.0, "IO0")
    v["SW2_IO0"] = escape("SW2", 1, 0.0, -2.0, "IO0")
    v["U1_IO0"] = escape("U1", 25, 2.0, 0.0, "IO0")
    route_poly([v["U1_IO0"], (v["U1_IO0"][0], 54.0), (v["R2_IO0"][0], 54.0), v["R2_IO0"]], "IO0", 0.25)
    route_poly([v["SW2_IO0"], (v["SW2_IO0"][0], 54.0), (v["R2_IO0"][0], 54.0)], "IO0", 0.25)

    v["U1_IO2"] = escape("U1", 24, 0.0, 2.0, "IO2")
    v["R3_IO2"] = escape("R3", 1, 0.0, 2.0, "IO2")
    route_poly([v["U1_IO2"], (v["U1_IO2"][0], 56.0), (74.0, 56.0), (74.0, 70.0), (v["R3_IO2"][0], 70.0), v["R3_IO2"]], "IO2", 0.25)

    v["R3_LED"] = escape("R3", 2, 1.8, 0.0, "LED_A")
    v["D1_LED"] = escape("D1", 2, 1.8, 0.0, "LED_A")
    route_poly([v["R3_LED"], (v["R3_LED"][0], 69.0), (v["D1_LED"][0], 69.0), v["D1_LED"]], "LED_A", 0.25)

    v["U1_TX"] = escape("U1", 35, 2.0, 0.0, "TXD0")
    v["J2_TX"] = escape("J2", 2, 2.0, 0.0, "TXD0")
    route_poly([v["U1_TX"], (59.0, v["U1_TX"][1]), (59.0, 42.0), (98.0, 42.0), (98.0, v["J2_TX"][1]), v["J2_TX"]], "TXD0", 0.25)

    v["U1_RX"] = escape("U1", 34, 2.0, 0.0, "RXD0")
    v["J2_RX"] = escape("J2", 3, 2.0, 0.0, "RXD0")
    route_poly([v["U1_RX"], (63.0, v["U1_RX"][1]), (63.0, 40.0), (102.0, 40.0), (102.0, v["J2_RX"][1]), v["J2_RX"]], "RXD0", 0.25)

    outline = [(0, 0), (110, 0), (110, 88), (0, 88)]
    edges = []
    for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]):
        edges.append(
            "\t(gr_line\n"
            f"\t\t(start {x1:.4f} {y1:.4f})\n"
            f"\t\t(end {x2:.4f} {y2:.4f})\n"
            "\t\t(stroke (width 0.1) (type solid))\n"
            '\t\t(layer "Edge.Cuts")\n'
            f'\t\t(uuid "{uid()}")\n'
            "\t)"
        )

    zone = (
        "\t(zone\n"
        '\t\t(net_name "GND")\n'
        '\t\t(layer "F.Cu")\n'
        f'\t\t(uuid "{uid()}")\n'
        "\t\t(hatch edge 0.5)\n"
        "\t\t(connect_pads (clearance 0.25))\n"
        "\t\t(min_thickness 0.2)\n"
        "\t\t(fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))\n"
        "\t\t(polygon\n"
        "\t\t\t(pts\n"
        "\t\t\t\t(xy 1 14) (xy 109 14) (xy 109 87) (xy 1 87)\n"
        "\t\t\t)\n"
        "\t\t)\n"
        "\t)"
    )

    header = (ROOT / "gen" / "empty.kicad_pcb").read_text(encoding="utf-8")
    if not header.rstrip().endswith(")"):
        raise RuntimeError("empty board template missing")
    body = header.rstrip()[:-1]
    parts = [body]
    parts.extend(fp_blocks)
    parts.extend(edges)
    parts.extend(tracks)
    parts.append(zone)
    parts.append(")\n")
    pcb_path.write_text("\n".join(parts), encoding="utf-8")
    return pcb_path


def main() -> None:
    sch = build_schematic()
    print("wrote", sch)


if __name__ == "__main__":
    main()
