"""Install a static copy of the electronics on the unmodified parametric R01."""
import FreeCAD as App, Part, FreeCADGui as Gui, Spreadsheet
from pathlib import Path
Gui.showMainWindow()
base=Path(__file__).resolve().parent
out=base/'out'
V=App.Vector
world=App.Placement(V(-206,110,20),App.Rotation(V(0,-1,0),V(0,0,1),V(-1,0,0),'ZXY'))
print("Reading module")
src=App.openDocument(str(out/'PCB160_TinyBee.FCStd'))
src.recompute()
data=[(o.ModuleID,o.Shape.copy(),o.Tint) for o in src.Objects
      if hasattr(o,'ModuleID') and o.ModuleID!='Reference_Left']
assert len(data)==86 and all(s.isValid() for n,s,c in data)
App.closeDocument(src.Name)
print("Opening machine")
d=App.openDocument(str(base.parent/'freecad/PCB160_R01.FCStd'))
print("Machine loaded")
group=d.addObject('App::DocumentObjectGroup','TinyBee')
group.Label='15  Блок управления · TinyBee'
for n,s,c in data:
    o=d.addObject('Part::Feature','Control')
    group.addObject(o)
    o.Label=n
    o.Shape=s
    o.Placement=world.multiply(s.Placement)
    o.setExpression('Placement.Base.x',f'{o.Placement.Base.x:.9f} mm - Params.SideShift')
    o.ViewObject.ShapeColor=tuple(int(c[i:i+2],16)/255. for i in [1,3,5])
    o.ViewObject.DisplayMode='Shaded'
d.recompute()
view=Gui.activeDocument().activeView()
rot=App.Rotation(V(0,0,1),-44).multiply(App.Rotation(V(1,0,0),68))
pos=V(0,14,147)+rot.multVec(V(0,0,850))
xyz=lambda v:' '.join(str(x) for x in v)
view.setCamera(f"""#Inventor V2.1 ascii
OrthographicCamera {{
  position {xyz(pos)}
  orientation {xyz(rot.Axis)} {rot.Angle}
  nearDistance 1
  farDistance 2000
  focalDistance 850
  height 750
}}""")
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
path=out/'PCB160_With_TinyBee.FCStd'
print("Saving assembly")
d.saveAs(str(path))
App.closeDocument(d.Name)
print("Opening machine")
d=App.openDocument(str(path))
d.recompute()
assert len(d.TinyBee.Group)==86
assert sum(hasattr(o,'StepID') for o in d.Objects)==636
assert all(o.isValid() for o in d.Objects)
def check():
    new=Part.makeCompound([o.Shape for o in d.TinyBee.Group])
    step=Part.read(str(out/'TinyBee.step'))
    assert abs(new.Volume-step.Volume)<.05
    for a,b in zip(new.Solids,step.Solids):
        assert (a.CenterOfMass-b.CenterOfMass).Length<.001
    print('Reopened assembly: 636 + 86. STEP positions OK.')
check()
App.closeDocument(d.Name)
