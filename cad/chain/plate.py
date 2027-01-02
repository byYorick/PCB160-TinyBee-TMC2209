"""Standalone A01 on a local XY datum. Compare the saved native solid to the assembly STEP."""
from pathlib import Path
import csv
import FreeCAD as App, FreeCADGui as Gui, Part
from plates import BACK_Z, BACK_HEIGHT

Gui.showMainWindow()
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
out=Path(__file__).resolve().parent/'out'
V=App.Vector
doc=App.newDocument('A01')
with (out/'Rear_plates.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.reader(f,delimiter=';'))[1:]
assert len(rows)==42 and all(r[0]=='A01' for r in rows)
part=doc.addObject('Part::Box','Blank')
part.Length,part.Width,part.Height=100,BACK_HEIGHT,10
part.Label='Заготовка 100 × 200 × 10'
for side,title in [('', '01  Сквозные отверстия и резьбы'),('спереди','02  Цековки со стороны квадратов'),
                   ('сзади','03  Цековки со стороны кареток')]:
    tools=doc.addObject('Part::Compound','Tools')
    cutters=[]
    for i,r in enumerate(rows,1):
        if side and r[7]!=side:continue
        x,y=map(float,r[2:4])
        depth=float(r[9]) if side else 10
        bit=doc.addObject('Part::Cylinder','Bore')
        bit.Radius=float(r[8] if side else r[5])/2
        bit.Height=depth
        bit.Label=f'{i:02} · {r[4]} · {side or "сквозное"}'
        bit.Placement=App.Placement(V(x,y,10-depth if side=='спереди' else 0),App.Rotation())
        if side:
            bit.setExpression('Placement.Base.x',through[i-1].Name+'.Placement.Base.x')
            bit.setExpression('Placement.Base.y',through[i-1].Name+'.Placement.Base.y')
            if side=='спереди':bit.setExpression('Placement.Base.z','Blank.Height - Height')
        else:bit.setExpression('Height','Blank.Height')
        cutters.append(bit)
        bit.Visibility=False
    if not side:through=cutters
    tools.Links=cutters
    tools.Label=title
    op=doc.addObject('Part::Cut','Plate')
    op.Base,op.Tool=part,tools
    part.Visibility=tools.Visibility=False
    part=op
    doc.recompute()
part.Label='A01 · Плита кареток X'
part.ViewObject.ShapeColor=(.73,.80,.85)
part.ViewObject.LineWidth=1.0
part.Visibility=True
Gui.activeDocument().activeView().viewTop()
Gui.activeDocument().activeView().fitAll()
dest=out/'A01.FCStd'
doc.saveAs(str(dest))
App.closeDocument(doc.Name)
doc=App.openDocument(str(dest))
doc.recompute()
assert all(o.isValid() for o in doc.Objects)
plate=doc.getObjectsByLabel('A01 · Плита кареток X')[0]
assert len(plate.Shape.Solids)==1 and plate.Shape.isValid()
assert [o for o in doc.Objects if o.Visibility]==[plate]
solid=plate.Shape.copy()
solid.rotate(V(),V(1,0,0),90)
solid.translate(V(-50,85,BACK_Z))
assembly=Part.read(str(out/'A01.step'))
assert solid.cut(assembly).Volume<.0001 and assembly.cut(solid).Volume<.0001
print('Standalone A01 editable FreeCAD and machine STEP match')
App.closeDocument(doc.Name)
