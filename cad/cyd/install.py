"""Write the controller assembly and the optional full-machine variant."""
from pathlib import Path
import math, estop
import FreeCAD as App, Part, FreeCADGui as Gui, Spreadsheet
Gui.showMainWindow()
V=App.Vector
root=Path(__file__).resolve().parent
out=root/'out'
def camera(pos,angles,height):
    view=Gui.activeDocument().activeView()
    rot=App.Rotation(V(0,0,1),angles[0]).multiply(App.Rotation(V(1,0,0),angles[1]))
    loc=pos+rot.multVec(V(0,0,850))
    xyz=lambda v:' '.join(str(x) for x in v)
    view.setCamera(f"""#Inventor V2.1 ascii
OrthographicCamera {{
 position {xyz(loc)}
 orientation {xyz(rot.Axis)} {rot.Angle}
 nearDistance 1
 farDistance 2000
 focalDistance 850
 height {height}
}}""")
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
d=App.openDocument(str(out/'native.FCStd'))
g=[d.addObject('App::DocumentObjectGroup','Unit') for i in range(5)]
for a,label in zip(g,['01  Панель PETG','02  Экран · габариты','03  Винты и вставки','04  Корпус TinyBee с отверстиями','05  Аварийный останов']):
    a.Label=label
data=[]
for o in d.Objects:
    if not hasattr(o,'Tint'):continue
    n=o.Label
    i=4 if n.startswith('ES_') or n in ('Button','Stem','Ring') else 3 if n.startswith('04_') else 0 if n[:1]=='0' else 1 if n.startswith(('Touch','TFT','CYD','USB','Electronics')) else 2
    g[i].addObject(o)
    o.ViewObject.ShapeColor=tuple(int(o.Tint[k:k+2],16)/255 for k in (1,3,5))
    o.ViewObject.DisplayMode='Shaded'
    o.Visibility=True
    data.append((n,o.Shape.copy(),o.ViewObject.ShapeColor))
d.recompute()
camera(V(-238,-18,91),(-31,57),315)
d.saveAs(str(out/'PCB160_CYD.FCStd'))
App.closeDocument(d.Name)
d=App.openDocument(str(root.parent/'tinybee/out/PCB160_With_TinyBee.FCStd'))
base=estop.omit_old_bores(d)
old_stop={o.StepID:o for o in d.Objects if getattr(o,'StepID',None) in ('Ring','Stem','Button')}
safety=d.addObject('App::DocumentObjectGroup','Emergency')
safety.Label='17  Аварийный останов · верх корпуса'
group=d.addObject('App::DocumentObjectGroup','TouchPanel')
group.Label='16  Сенсорная панель · CYD'
tray=next(o for o in d.TinyBee.Group if o.Label=='01_Tray')
for n,s,c in data:
    if n.startswith('04_'):
        tray.Shape=s
        tray.setExpression('Placement.Base.x',f'{s.Placement.Base.x:.9f} mm - Params.SideShift')
        continue
    if n in old_stop:
        a=old_stop[n]
        for parent in list(a.InList):
            if parent.TypeId=='App::DocumentObjectGroup':parent.removeObject(a)
        safety.addObject(a)
    else:
        a=d.addObject('Part::Feature','DisplayItem')
        (safety if n.startswith('ES_') else group).addObject(a)
    a.Label=n
    a.Shape=s
    a.Visibility=True
    a.setExpression('Placement.Base.x',f'{a.Placement.Base.x:.9f} mm - Params.SideShift')
    a.ViewObject.ShapeColor=c
    a.ViewObject.DisplayMode='Shaded'
d.recompute()
camera(V(0,14,147),(-31,67),750)
dest=out/'PCB160_With_CYD.FCStd'
d.saveAs(str(dest))
App.closeDocument(d.Name)
d=App.openDocument(str(dest))
d.recompute()
assert sum(hasattr(o,'StepID') for o in d.Objects)==514 and len(d.TinyBee.Group)==86
assert len(d.TouchPanel.Group)==41 and len(d.Emergency.Group)==8
assert all(o.Visibility for o in d.Emergency.Group)
base_after=next(o.Shape for o in d.Objects if getattr(o,'StepID',None)=='01_Base')
assert abs(base.Volume-base_after.Volume)<.01 and base_after.isInside(V(117,-100,0),.001,False)
assert all(o.isValid() for o in d.Objects)
check={o.Label:o.Shape for o in d.TouchPanel.Group+d.Emergency.Group}
check['04_TinyBee_Tray_CYD']=next(o.Shape for o in d.TinyBee.Group if o.Label=='01_Tray')
for n,s,c in data:
    assert abs(s.Volume-check[n].Volume)<.01 and (s.Solids[0].CenterOfMass-check[n].Solids[0].CenterOfMass).Length<.001,n
print('Full assembly placement and volume OK: 511 + 86 + 41 + 8')
App.closeDocument(d.Name)
