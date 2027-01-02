"""PCB160 CYD 2.8 panel. FreeCAD 1.0, millimetres. Nominal R01 M8."""
from pathlib import Path
import math, gzip, json, itertools
import FreeCAD as App, Part, MeshPart
import estop as es
V=App.Vector
Z=V(0,0,1)
D=Path(__file__).resolve().parent
O=D/'out'
(O/'STL').mkdir(parents=True,exist_ok=True)
tiny=D.parent/'tinybee/out'
# Screen plane, centred on its back. USB on the operator's left.
cx,cy,cz=-238,-96,84
angle=30
panel=App.Placement(V(cx,cy,cz),App.Rotation(V(1,0,0),90-angle))
# TinyBee mounting wall. Positive normal faces into the electronics case.
wall=App.Placement(V(cx,-60,cz),App.Rotation(V(1,0,0),-90))
control=App.Placement(V(-206,110,20),App.Rotation(V(0,-1,0),V(0,0,1),V(-1,0,0),'ZXY'))
def move(s,p):
    a=s.copy()
    a.Placement=p.multiply(a.Placement)
    return a
def box(x,y,z,a,b,h,r=0):
    s=Part.makeBox(a,b,h,V(x,y,z))
    if r:s=s.makeFillet(r,[e for e in s.Edges if abs(e.tangentAt(0).z)>.99])
    return s
def cyl(x,y,z,d,t):return Part.makeCylinder(d/2,t,V(x,y,z))
def ring(x,y,z,d,t,hole):return cyl(x,y,z,d,t).cut(cyl(x,y,z-1,hole,t+2))
def cut(s,*a):return s.cut(list(a)).removeSplitter()
def fuse(s,*a):return s.fuse(list(a)).removeSplitter()
def polygon(points):
    return Part.makePolygon(points+[points[0]])
def bolt(x,y,z,m,l):
    h={2.5:4.5,3:5.5,4:7}[m]
    af={2.5:2,3:2.5,4:3}[m]
    p=polygon([V(x+af/math.sqrt(3)*math.cos(i*math.pi/3),y+af/math.sqrt(3)*math.sin(i*math.pi/3),z+.45*m) for i in range(6)])
    return cut(cyl(x,y,z,h,m).fuse(cyl(x,y,z-l,m-.06,l)),Part.Face(p).extrude(Z*m))
def sheet(z,w,h):return polygon([V(a*w/2,b*h/2,z) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
# Centre distances measured on a dual-USB module. Confirm by the fit gauge.
pw,ph,pt=86.,50.5,1.6
sx,sy=78.5,42.
pcb=[(x,y) for x in (-sx/2,sx/2) for y in (-sy/2,sy/2)]
corners=[(x,y) for x in (-48,48) for y in (-28,28)]
face=[(-10,-15),(10,15)]
back=[(-10,-17),(10,17)]
teal='#087572';dark='#233546';metal='#bdc9d2';brass='#cf963d'
parts={};prints={};log=[]
def report(*line):
    log.append(' '.join(map(str,line)))
    print(log[-1])
def add(n,s,c,frame=panel,printing=None):
    if printing is not None:prints[n]=(s.copy(),printing)
    parts[n]=(move(s,frame) if frame else s,c)
# 3.2 mm back. The open-top cable notch avoids a long FDM bridge.
shell=cut(box(-54,-34,0,108,68,25,8),box(-51,-31,3.2,102,62,24,5),
          box(-56,-18,8,8,36,19))
shell=fuse(shell,*[cyl(x,y,3,7,15) for x,y in pcb],*[cyl(x,y,3,10,22) for x,y in corners])
shell=cut(shell,*[cyl(x,y,11.5,3.2,8) for x,y in pcb],*[cyl(x,y,17,4.1,9) for x,y in corners],
          *[cyl(x,y,-1,4.6,6) for x,y in face])
add('01_Panel',shell,teal,printing=0)
# Flare away from the screen, across the full thickness. Keep glass unloaded.
bezel=cut(box(-54,-34,25,108,68,2.4,8),
          Part.makeLoft([sheet(24,62,46),sheet(28.4,70.8,54.8)],True),
          *[cyl(x,y,24,3.5,5) for x,y in corners])
# Lower engraved marks on the two sides.
for sign in (-1,1):
    for yy in (-8,0,8):
        pts=[V(sign*(42+u),yy+v,26.8) for u,v in [(-3,-2),(3,0),(3,2),(-3,0)]]
        bezel=cut(bezel,Part.Face(polygon(pts)).extrude(Z))
add('02_Bezel',bezel,dark,printing=180)
for i,(x,y) in enumerate(corners):
    add('Lid_insert%d'%i,ring(x,y,21,4.1,4,3),brass)
    add('Lid_M3x8_%d'%i,bolt(x,y,27.4,3,8),metal)
for i,(x,y) in enumerate(pcb):
    add('Board_insert%d'%i,ring(x,y,14,3.2,4,2.5),brass)
    add('Board_washer%d'%i,ring(x,y,18+pt,5.5,.5,2.7),'#f8f2de')
    add('Board_M25x6_%d'%i,bolt(x,y,18+pt+.5,2.5,6),metal)
# Design envelope. Not a complete electrical model.
card=cut(box(-pw/2,-ph/2,18,pw,ph,pt,1),*[cyl(x,y,17,3.2,4) for x,y in pcb])
add('CYD_2432S028R',card,'#dbb135')
add('Touch_frame',box(-35,-25,18+pt,70,50,4,1),'#1c2431')
add('TFT_320x240',box(-28.8,-21.6,22+pt,57.6,43.2,.1,.4),'#162b41')
add('Electronics_limit',box(-33,-23,10,68,46,8,2),'#34494c')
for i,y in enumerate((-8,8)):
    add('USB_limit%d'%i,box(-45,y-5,14,12,10,4),metal)
# Hollow triangular adapter. Print on one cheek with bores horizontal.
co=math.cos(math.radians(angle));si=math.sin(math.radians(angle))
def section(x,width,z0,z1,rear,offset):
    def front(z):return cy+(z-cz)*si/co+offset/co
    pts=[V(x,y,z) for y,z in [(rear,z0),(rear,z1),(front(z1),z1),(front(z0),z0)]]
    return Part.Face(polygon(pts)).extrude(V(width,0,0))
bracket=cut(section(cx-21,42,60,108,-60,0),section(cx-22,44,66,100,-70,10))
bores=[]
for prefix,sites,fr in [('Wall',back,wall),('Face',face,panel)]:
    for i,(x,y) in enumerate(sites):
        bores.append(move(cyl(x,y,-8,5.2,9),fr))
        add(prefix+'_insert%d'%i,ring(x,y,-6,5.2,6,4),brass,fr)
        add(prefix+'_wash%d'%i,ring(x,y,3.2,9,.8,4.3),metal,fr)
        add(prefix+'_M4x10_%d'%i,bolt(x,y,4,4,10),metal,fr)
bracket=cut(bracket,*bores)
add('03_Wedge',bracket,dark,None,90)
# Gauge replicates screw centres and the outer rim of the PCB support bosses.
gauge=cut(box(-44,-26,0,88,52,2,4),box(-35,-18,-1,70,36,4,2))
gauge=fuse(gauge,*[cyl(x,y,1,7,7) for x,y in pcb])
gauge=cut(gauge,*[cyl(x,y,1.5,3.2,8) for x,y in pcb])
prints['00_Fit_CYD']=(gauge,0)
# Original files remain read-only. Move one physical button, eliminate both old cuts.
src=App.openDocument(str(tiny/'PCB160_With_TinyBee.FCStd'))
src.recompute()
context={o.StepID:o.Shape.copy() for o in src.Objects if hasattr(o,'StepID')}
colors={o.StepID:o.Tint for o in src.Objects if hasattr(o,'StepID')}
ctrl={o.Label:o.Shape.copy() for o in src.TinyBee.Group}
assert len(context)==514 and len(ctrl)==86
oldbase=context['01_Base']
base=es.omit_old_bores(src)
context['01_Base']=base
nominal=cut(base,cyl(117,-100,-31,22.5,48),cyl(117,-100,-31,34,42))
print("Volumes",base.Volume,oldbase.Volume,nominal.Volume)
assert abs(nominal.Volume-oldbase.Volume)<.05 and base.Volume>oldbase.Volume+38000
prints['05_Base_CYD']=(base,0)
stop=es.make_stop(context.pop('Button'),context.pop('Stem'))
context.pop('Ring')
App.closeDocument(src.Name)
old=ctrl['01_Tray']
tray=cut(old,*[move(cyl(x,y,-1,4.6,6),wall) for x,y in back])
assert abs((old.Volume-tray.Volume)-2*math.pi*2.3**2*3.2)<.01
prior=tray
tray=tray.cut(es.cylinder(143,11.25,8)).removeSplitter()
assert abs(prior.Volume-tray.Volume-math.pi*11.25**2*3.2)<.01
prints['04_TinyBee_Tray_CYD']=(move(tray,control.inverse()),0)
ctrl['01_Tray']=tray
report('Tray CYD: two Ø4.6 in front and Ø22.5 in top wall, E-stop centre',es.X,es.Y,es.Z)
report('Base: former Ø22.5 and Ø34 recess removed, restored cm3',round((base.Volume-oldbase.Volume)/1000,2))
for n,(s,c) in parts.items():
    assert s.isValid() and len(s.Solids)==1,n
report(len(parts),'valid new bodies, replacement tray',tray.isValid())
def verify(pairs):
    num=0
    for (n,a),(m,b) in pairs:
        if not a.BoundBox.intersect(b.BoundBox):continue
        num+=1
        vol=a.common(b).Volume
        assert vol<.0001,(n,m,vol)
    return num
shapes={n:s for n,(s,c) in parts.items()}
stops={n:s for n,(s,c) in stop.items()}
assert all(s.isValid() and len(s.Solids)==1 for s in stops.values())
allothers={**context,**ctrl,**shapes}
report('E-stop internal and external exact checks',verify(itertools.combinations(stops.items(),2)),verify(itertools.product(stops.items(),allothers.items())))
access=es.cylinder(154,40,120)
verify(itertools.product([('Access',access)],allothers.items()))
pressed=stops['Button'].copy()
pressed.translate(V(0,0,-5))
verify(itertools.product([('Pressed',pressed)],{**allothers,**{n:s for n,s in stops.items() if n not in ('Button','Stem')}}.items()))
report('Access Ø80 above collar for 120 mm, 5 mm nominal head stroke OK')
# Check wire exit under the contact block, outside PCB and CYD screw envelopes.
exitspace=box(es.X-11,es.Y-9,85,22,18,22)
verify(itertools.product([('Terminals',exitspace)],allothers.items()))
report('Terminal space 22 x 18 x 22 mm below contact block clear')
report('Exact checks, no overlaps inside module',verify(itertools.combinations(shapes.items(),2)))
report('Exact checks vs machine + TinyBee',verify(itertools.product(shapes.items(),{**context,**ctrl}.items())))
# Check swept X limits regardless of Y and Z. Uses native FreeCAD motion expressions.
import csv
rows=csv.DictReader((D.parent/'t2c/z40/out/parts.csv').open(encoding='utf-8-sig'),delimiter=';')
xs={r['name'] for r in rows}|{n for n in context if n.startswith('X_block')}
ys={a[0] for a in json.load(gzip.open(D.parent/'t2c/z40/out/2040/scene.json.gz'))[1] if a[2]=='Y'}|{'Pins001'}
right=max(s.optimalBoundingBox(False).XMax for s in shapes.values())
for names,motion,label in [(xs,90,'XZ'),(ys,0,'Y')]:
    x,n=min((context[k].optimalBoundingBox(False).XMin-motion,k) for k in names)
    assert x>max(right,es.X+40)
    report(label,len(names),'swept X separation mm',round(x-right,3),n)
plug=move(box(-85,-17,9,40,34,13),panel)
report('USB plug clearance intersections tested',verify(itertools.product([('Plug',plug)],{**shapes,**ctrl,**context}.items())))
for n,(s,how) in sorted(prints.items()):
    a=s.copy()
    if how:a.rotate(V(),V(0,1,0) if how==90 else V(1,0,0),how)
    b=a.optimalBoundingBox(False)
    a.translate(V(-b.XMin,-b.YMin,-b.ZMin))
    mesh=MeshPart.meshFromShape(Shape=a,LinearDeflection=.03,AngularDeflection=.14,Relative=False)
    assert mesh.isSolid() and mesh.countComponents()==1,n
    mesh.write(str(O/'STL'/(n+'.stl')))
    report(n,'closed, 1 component, mm',*(round(x,2) for x in [b.XLength,b.YLength,b.ZLength]),'solid cm3',round(s.Volume/1000,2))
sub=Part.makeCompound(list(shapes.values()))
sub.exportStep(str(O/'CYD.step'))
step=O/'CYD.step'
step.write_bytes(b'\n'.join(l.rstrip() for l in step.read_bytes().splitlines())+b'\n')
test=Part.read(str(step))
assert len(test.Solids)==len(parts) and test.isValid()
report('STEP readback OK',len(test.Solids))
case=Part.makeCompound([tray,ctrl['02_Lid'],*stops.values()])
file=O/'EStop.step'
case.exportStep(str(file))
file.write_bytes(b'\n'.join(l.rstrip() for l in file.read_bytes().splitlines())+b'\n')
backread=Part.read(str(file))
assert len(backread.Solids)==10 and backread.isValid()
report('E-stop STEP readback OK',len(backread.Solids))
d=App.newDocument('PCB160_CYD')
for n,(s,c) in {**parts,**stop,'04_TinyBee_Tray_CYD':(tray,teal)}.items():
    o=d.addObject('Part::Feature','Item')
    o.Label=n
    o.Shape=s
    o.addProperty('App::PropertyString','Tint')
    o.Tint=c
d.recompute()
d.saveAs(str(O/'native.FCStd'))
(O/'check.log').write_text('\n'.join(log)+'\n')
def meshes(name,objects):
    with gzip.open(O/(name+'.json.gz'),'wt') as f:
        f.write('[')
        for i,(n,(s,c)) in enumerate(objects.items()):
            vs,fs=s.tessellate(.09)
            if i:f.write(',')
            json.dump([n,c,[[round(x,4) for x in v] for v in vs],fs],f,separators=(',',':'))
        f.write(']')
meshes('panel',parts)
meshes('stop',stop)
source=App.openDocument(str(tiny/'PCB160_TinyBee.FCStd'))
tints={o.ModuleID:o.Tint for o in source.Objects if hasattr(o,'ModuleID')}
meshes('controls',{n:(s,tints[n]) for n,s in ctrl.items()})
meshes('machine',{n:(s,colors[n]) for n,s in context.items()})
