"""Re-read assembly STEP in world coordinates and inspect the three printed parts."""
from pathlib import Path
import cadquery as cq
import numpy as np

import os
out = Path(os.environ.get('FRAME_OUT', Path(__file__).resolve().parent / 'out'))
shapes = cq.importers.importStep(str(out/'PCB160_M8_frame.step')).solids().vals()
frame = sorted([s for s in shapes if s.Volume() > 1e6], key=lambda s: s.Center().x)
assert len(frame) == 3
for name, solid, edges, height in zip(('L','base','R'),frame,[(-202,-134),(-140,140),(134,202)],[265,16,265]):
    b = solid.BoundingBox()
    assert np.allclose([b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax],
                       [*edges,-140,140,-30,height],atol=.001)
    print(name, 'X',edges,'Y -140 to 140, Z -30 to',height)
# Sample both mating faces along their full height at the front and back edges.
for sign, side in [(-1,frame[0]),(1,frame[2])]:
    for y in [-139.9,139.9]:
        for z in [-29.9,0,15.9]:
            assert frame[1].isInside(cq.Vector(139.9*sign,y,z))
            assert side.isInside(cq.Vector(140.1*sign,y,z))
print('Common fascia height 46 at both joints and both ends.')
# Larger-than-M8 probes measure CAD clearance through all three parts, independent of hardware.
for y in [-62,92]:
    probe = cq.Solid.makeCylinder(4.79,430,cq.Vector(-215,y,-10),cq.Vector(1,0,0))
    assert all(probe.intersect(o).Volume() < 1e-5 for o in frame)
    print('Through gauge 9.58 mm at Y', y, 'OK')
