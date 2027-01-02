"""Install the flexible chain into a copy of the E-stop and CYD assembly."""
from pathlib import Path
import gzip, json, z2020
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
print("Opening model")
d=App.openDocument(str(out/'native.FCStd'))
data={o.RouteID:(o.Shape.copy(),o.Section,o.Tint) for o in d.Objects if hasattr(o,'RouteID')}
assert len(data)==90
App.closeDocument(d.Name)
print("Opening model")
d=App.openDocument(str(root.parent/'cyd/out/PCB160_With_CYD.FCStd'))
print("Opened CYD")
d.recompute()
z2020.relocate(d)
print("Single rear plate installed")
groups={}
source={o.StepID:o for o in d.Objects if hasattr(o,'StepID')}
replaced=json.loads(gzip.decompress((out/'replaced.json.gz').read_bytes()))
old_by_name={next((n for n in data if n.split('_')[0]==old.split('_')[0] and n.split('_')[-1]==old.split('_')[-1]),old):source[old] for old in replaced if old!='A12'}
assert len(old_by_name)==38 and old_by_name.keys()<=data.keys()
for key,name,label in [('Z40','StandardZ','22  Ось Z · квадрат 20×20×200'),('Fixed','CableMount','18  Опора цепи X'),('Arm','HeadMount','19  Кронштейн A09'),('Carrier','DragChain','20  Гибкая цепь 15×30'),('Wires','WireRoute','21  Кабели головки')]:
    groups[key]=d.addObject('App::DocumentObjectGroup',name)
    groups[key].Label=label
for n,(s,g,c) in data.items():
    if n in old_by_name:
        o=old_by_name[n]
        o.StepID=n
    else:
        o=d.addObject('Part::Cut' if n in z2020.plates else 'Part::Feature','Route')
        groups[g].addObject(o)
    o.addProperty('App::PropertyString','RouteID','PCB160')
    o.RouteID=n
    o.Label=n
    if n in ('A09','A02L','A02R'):
        obsolete=[o.Base,o.Tool]
    if n in z2020.plates:
        w,h,t,z,y,holes=z2020.plates[n]
        blank=d.addObject('Part::Box','Blank')
        blank.Length=w
        blank.Width=h
        blank.Height=t
        blank.Placement=App.Placement(V(-w/2,y,z),App.Rotation())
        if n=='A09':
            blank.setExpression('Length','Params.BridgeWidth')
            blank.setExpression('Width','Params.BridgeDepth')
            blank.setExpression('Placement.Base.x','-Params.BridgeWidth / 2')
            blank.setExpression('Placement.Base.y','59 mm - Params.BridgeDepth / 2')
        if n.startswith('X_'):
            blank.Placement=App.Placement(V(-w/2,y+t,z),App.Rotation(V(1,0,0),90))
        tools=d.addObject('Part::Compound','ThroughHoles')
        cutters=[]
        for u,v,diam in holes:
            bit=d.addObject('Part::Cylinder','Drill')
            bit.Height=t+2
            bit.Radius=diam/2
            bit.Placement=blank.Placement.multiply(App.Placement(V(u,v,-1),App.Rotation()))
            if n=='A09' and diam==3.5:
                for axis,val,ref in [('x',u-40,0),('y',v+34,59)]:
                    bit.setExpression('Placement.Base.'+axis,f'{val} mm '+('+' if val>ref else '-')+' Params.PitchDelta')
            bit.Visibility=False
            cutters.append(bit)
        tools.Links=cutters
        o.Base=blank
        o.Tool=tools
        blank.Visibility=tools.Visibility=False
    elif n in ('A02L','A02R'):
        x=-32 if n=='A02L' else 32
        blank=d.addObject('Part::Box','Square200')
        blank.Length=blank.Width=20
        blank.Height=200
        blank.Placement=App.Placement(V(x-10,55,140),App.Rotation())
        tools=d.addObject('Part::Compound','TapSet')
        cutters=[]
        for pos,axis,diam,h in z2020.taps(x):
            bit=d.addObject('Part::Cylinder','Tap')
            bit.Height=h
            bit.Radius=diam/2
            bit.Placement=App.Placement(V(*pos),App.Rotation(V(0,0,1),V(*axis)))
            bit.Visibility=False
            cutters.append(bit)
        tools.Links=cutters
        o.Base=blank
        o.Tool=tools
        tools.Visibility=blank.Visibility=False
    elif n!='A01':o.Shape=s
    if g in ('Arm','Z40'):o.setExpression('Placement.Base.x',f'{s.Placement.Base.x:.9f} mm + Params.PosX')
    if n.startswith('motor_M'):
        p=s.optimalBoundingBox(False).Center
        for axis,val,ref in [('x',p.x,0),('y',p.y,59)]:
            expr=f'{getattr(s.Placement.Base,axis)} mm '+('+' if val>ref else '-')+' Params.PitchDelta'
            o.setExpression('Placement.Base.'+axis,expr+(' + Params.PosX' if axis=='x' else ''))
    if n in ('A09','A02L','A02R'):
        while obsolete:
            old=obsolete.pop()
            if old.InList or not old.TypeId.startswith('Part::'):continue
            children=[c for c in old.OutList if c.TypeId.startswith('Part::')]
            d.removeObject(old.Name)
            obsolete.extend(children)
    o.ViewObject.ShapeColor=tuple(int(c[k:k+2],16)/255 for k in (1,3,5))
    o.ViewObject.DisplayMode='Shaded'
    o.Visibility=True
    if n=='A01':
        for child in o.OutListRecursive:
            if child.TypeId.startswith('Part::'):child.Visibility=False
d.recompute()
camera(V(0,13,180),(-29,65),748)
dest=out/'PCB160_Chain.FCStd'
print("Saving assembly")
d.saveAs(str(dest))
App.closeDocument(d.Name)
print("Opening model")
d=App.openDocument(str(dest))
d.recompute()
assert all(o.isValid() for o in d.Objects)
seen={o.RouteID:o for o in d.Objects if hasattr(o,'RouteID')}
assert seen.keys()==data.keys()
for n,o in seen.items():
    s=data[n][0]
    assert (o.Shape.Solids[0].CenterOfMass-s.Solids[0].CenterOfMass).Length<.001,n
    assert abs(o.Shape.Volume-s.Volume)<.001,n
print('Reopened',len(data),'items. All positions and volumes OK. Total',646-len(replaced)+len(data))
App.closeDocument(d.Name)
