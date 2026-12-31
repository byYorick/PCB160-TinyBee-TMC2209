"""Generate a pin-free pad and an 80 x 40 mm engraving test from pcb100/."""
from math import pi, isclose
from pathlib import Path
import xml.etree.ElementTree as ET

import cadquery as cq
import ezdxf

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "build160" / "DXF"
W, H, T, R = 205, 200, 10, 3
HOLES = [(x, y) for x in (7.5, 197.5) for y in (17, 183)]


def centers(doc, layer):
    return sorted(tuple(e.dxf.center)[:2] for e in doc.modelspace()
                  if e.dxf.layer == layer and e.dxftype() == "CIRCLE")


def make_pad():
    # Keep the PCB pad's perimeter and drill pattern, drop both dowel sockets.
    pad = ezdxf.readfile(SOURCE / "pad.dxf")
    table = ezdxf.readfile(SOURCE / "table.dxf")
    assert pad.units == table.units == ezdxf.units.MM
    assert centers(table, "DRILL_D3_3_TAP_M4") == [(x+5, y+5) for x,y in HOLES]
    space = pad.modelspace()
    for e in list(space):
        if e.dxf.layer == "PIN_D3_DEPTH8_8":
            space.delete_entity(e)
    pad.layers.remove("PIN_D3_DEPTH8_8")
    assert len(space) == 9
    outline, = space.query("LWPOLYLINE")
    assert outline.closed and list(outline.get_points("xy")) == [
        (R,0), (W-R,0), (W,R), (W,H-R), (W-R,H), (R,H), (0,H-R), (0,R)]
    for layer, r in (("THRU_D4_5", 2.25), ("TOP_D8_DEPTH4_5", 4)):
        assert centers(pad, layer) == HOLES
        assert all(e.dxf.radius == r for e in space if e.dxf.layer == layer)
    pad.saveas(HERE / "pad-engraving.dxf")
    assert not ezdxf.readfile(HERE / "pad-engraving.dxf").audit().has_errors

    solid = (cq.Workplane("XY").box(W, H, T, centered=False).edges("|Z").fillet(R)
             .faces(">Z").workplane(origin=(0,0,T)).pushPoints(HOLES)
             .cboreHole(4.5, 8, 4.5))
    filename = str(HERE / "pad-engraving.step")
    cq.exporters.export(solid, filename)
    step = Path(filename)
    step.write_text("".join(line.rstrip() + "\n" for line in step.read_text().splitlines()))
    part, = cq.importers.importStep(filename).solids().vals()
    expected = (W*H-(4-pi)*R**2)*T - 4*pi*(2.25**2*(T-4.5)+4**2*4.5)
    assert part.isValid() and isclose(part.Volume(), expected, abs_tol=1e-5)
    for x, y in HOLES:
        assert not part.isInside((x,y,1)) and part.isInside((x+3,y,5))
        assert not part.isInside((x+3,y,6)) and part.isInside((x+4.1,y,6))
    print("STEP and DXF OK: 205 x 200 x 10, R3, four M4 locations match table.")


def make_sample():
    # Coordinates are local to the front left of the work. No stock outline.
    paths = [
        [(10,14),(10,26),(16,26),(18,24),(18,21),(16,19),(10,19)],
        [(29,24),(27,26),(23,26),(21,24),(21,16),(23,14),(27,14),(29,16)],
        [(32,14),(32,26),(38,26),(40,24),(40,22),(38,20),(32,20)],
        [(38,20),(40,18),(40,16),(38,14),(32,14)],
        [(45,23),(49,26),(49,14)], [(45,14),(53,14)],
        [(62,26),(58,26),(56,24),(56,16),(58,14),(62,14),(64,16),(64,19),(62,21),(56,21)],
        [(69,14),(67,16),(67,24),(69,26),(73,26),(75,24),(75,16),(73,14),(69,14)],
        [(5,30),(5,35),(12,35)], [(30,6),(50,6)],
        [(30,4),(30,8)], [(40,5),(40,7)], [(50,4),(50,8)]
    ]
    doc = ezdxf.new("R2010", units=ezdxf.units.MM)
    doc.layers.add("ENGRAVE")
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="80mm",
                     height="40mm", viewBox="0 0 80 40", fill="none",
                     stroke="#162638", **{"stroke-width":"0.32","stroke-linejoin":"round"})
    for line in paths:
        doc.modelspace().add_lwpolyline(line, dxfattribs={"layer":"ENGRAVE"})
        ET.SubElement(svg, "polyline", points=" ".join(f"{x},{40-y}" for x,y in line))
    doc.saveas(HERE / "sample-80x40.dxf")
    ET.indent(svg)
    ET.ElementTree(svg).write(HERE / "sample-80x40.svg", encoding="utf-8")
    check = ezdxf.readfile(HERE / "sample-80x40.dxf")
    assert check.units == ezdxf.units.MM and not check.audit().has_errors
    dxf_paths = [list(e.get_points("xy")) for e in check.modelspace()]
    svg_paths = [[(int(x),40-int(y)) for x,y in
                  (p.split(",") for p in line.get("points").split())]
                 for line in ET.parse(HERE / "sample-80x40.svg").getroot()]
    assert paths == dxf_paths == svg_paths
    assert all(0 < x < 80 and 0 < y < 40 for line in paths for x,y in line)
    print(f"SVG and DXF OK: {len(paths)} matching polylines, 80 x 40 stock.")


if __name__ == "__main__":
    make_pad()
    make_sample()
