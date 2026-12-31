"""Nominal XY projection for external routing. The cutting diameter can differ from the shank."""
from pathlib import Path
import cadquery as cq
from OCP.BRepTools import BRepTools
out=Path(__file__).resolve().parent/'out'
def read(name):
    shape=cq.Shape.importBrep(str(out/(name+'.brep')))
    BRepTools.Clean_s(shape.wrapped)  # Discard cached display triangulations before metrology.
    return shape

def inside_edge(s):
    b=s.BoundingBox()
    assert b.xmin*b.xmax>0
    return min(abs(b.xmin),abs(b.xmax))

face=max(read('FR4_blank').Faces(),key=lambda f:f.Area())
wires=sorted(face.innerWires(),key=lambda w:w.Center().x)
assert len(wires)==2
limits={'Round_hole':inside_edge(wires[0]), 'Slot':inside_edge(wires[1])}
for name in ['Pins','Board_clamps']:
    limits[name]=min(inside_edge(s) for s in read(name).Solids())
print('Nominal XY only, mm. Blank centred, finished board 160 x 160. No allowance or runout.')
print('Nearest |X|:',{k:round(v,4) for k,v in limits.items()})
print('Cutting diameter, centre offset |X|, remaining gap (negative means overlap with opening):')
for diameter in [1.,1.5,2.,3.175]:
    print(diameter,80+diameter/2,{k:round(v-80-diameter,4) for k,v in limits.items()})
assert abs(limits['Slot']-83.15)<1e-5
