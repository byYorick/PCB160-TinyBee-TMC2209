"""Export nominal complete CYD, Z40 and chain even with hidden FreeCAD groups."""
from pathlib import Path
import sys
import FreeCAD as App, Part, Spreadsheet
root=Path(__file__).resolve().parent
d=App.openDocument(str(root/'out/PCB160_Chain.FCStd'))
d.recompute()
assert all(o.isValid() for o in d.Objects)
assert all(abs(float(p))<.0001 for p in (d.Params.PosX,d.Params.PosY,d.Params.PosZ))
objects={o.Name:o for o in d.Objects if hasattr(o,'StepID') or hasattr(o,'RouteID')}
for group in [d.TinyBee,d.TouchPanel,d.Emergency]:
    objects.update({o.Name:o for o in group.Group})
assert len(objects)==697
shapes=[o.Shape for o in objects.values()]
assert all(s.isValid() and len(s.Solids)==1 for s in shapes)
dest=Path(sys.argv[1]).resolve()
Part.makeCompound(shapes).exportStep(str(dest))
check=Part.read(str(dest))
assert check.isValid() and len(check.Solids)==len(shapes)
assert abs(check.Volume-sum(s.Volume for s in shapes))<.1
print(len(check.Solids),'solids. Complete STEP readback OK')
App.closeDocument(d.Name)
