"""Verify the standalone chain macro with a reopened FreeCAD document. No save."""
import FreeCAD as App, Part, Spreadsheet, math
from pathlib import Path
from itertools import combinations
root=Path(__file__).resolve().parent
doc=App.openDocument(str(root/'out/PCB160_Chain.FCStd'))
macro=compile((root/'PCB160_Chain.FCMacro').read_bytes(),'PCB160_Chain.FCMacro','exec')
items={o.RouteID:o for o in doc.Objects if hasattr(o,'RouteID')}
assert len(items)==90
assert not any(getattr(o,'StepID','')=='A12' for o in doc.Objects)
assert len(items['A01'].Shape.Solids)==1
for x,z in [(-90,20),(90,-20),(13.7,5.5),(0,0)]:
    doc.Params.set('B18',f'={x} mm')
    doc.Params.set('B20',f'={z} mm')
    doc.recompute()
    exec(macro,{})
    assert all(o.isValid() for o in doc.Objects)
    assert abs(items['A01'].Shape.BoundBox.Center.x-x)<.001
    assert abs(items['03_Arm'].Shape.BoundBox.Center.x-34-x)<.001
    assert abs(items['Link_17'].Shape.optimalBoundingBox(False).Center.x-50-x)<.001
    assert abs(items['bridge_M5x30_117'].Shape.BoundBox.Center.x-32-x)<.001
    assert abs(items['A02L'].Shape.BoundBox.Center.x+32-x)<.001
    assert abs(items['A10'].Shape.BoundBox.Center.x-x)<.001
    assert abs(items['Wire_BLDC'].Shape.Volume/(9*math.pi)-1291.75)<.15
    end=App.Vector(x,0,297+z)
    assert items['Wire_BLDC'].Shape.distToShape(Part.Vertex(end))[0]<.001
    fan=next(o for o in doc.Objects if getattr(o,'StepID',None)=='fan')
    assert fan.Shape.distToShape(Part.Vertex(end))[0]<.001
    print('Macro OK',x,z)
App.closeDocument(doc.Name)
