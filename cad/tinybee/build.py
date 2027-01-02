"""PCB160 R01 M8 controller module. FreeCAD 1.0, millimetres.
Local u = 110 - Y, v = Z - 20, w = -206 - X. Rear of tray is w=0.
The frame is a reference. No machine part is drilled or replaced.
"""
from pathlib import Path
import math, json, itertools, gzip, sys
import FreeCAD as App
import Part, MeshPart
V=App.Vector
root=Path(__file__).resolve().parent
out=root/'out'
out.mkdir(exist_ok=True)
Z=V(0,0,1)
world=App.Placement(V(-206,110,20),App.Rotation(V(0,-1,0),V(0,0,1),V(-1,0,0),'ZXY'))
def placed(s,p):
    a=s.copy()
    a.Placement=p.multiply(a.Placement)
    return a
def box(x,y,z,a,b,c,r=0,axis=2):
    s=Part.makeBox(a,b,c,V(x,y,z))
    if r:s=s.makeFillet(r,[e for e in s.Edges if abs(e.tangentAt(0)[axis])>.99])
    return s
def cyl(x,y,z,d,t):
    return Part.makeCylinder(d/2,t,V(x,y,z))
def ring(x,y,z,d,t,hole):
    return cyl(x,y,z,d,t).cut(cyl(x,y,z-1,hole,t+2))
def prism(poly,z,t,r=0):
    pts=[V(x,y,z) for x,y in poly]
    a=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(Z*t)
    if r:a=a.makeFillet(r,[e for e in a.Edges if abs(e.tangentAt(0)[2])>.999])
    return a
def hexagon(x,y,z,af,t):
    return prism([(x+af/math.sqrt(3)*math.cos(i*math.pi/3),
                   y+af/math.sqrt(3)*math.sin(i*math.pi/3)) for i in range(6)],z,t)
def cut(shape,*cutters):
    return shape.cut(list(cutters)).removeSplitter()
def fuse(base,*others):
    return base.fuse(list(others)).removeSplitter()

# Import only the reference pose of the earlier machine.
src=App.openDocument(str(root.parent/'freecad/PCB160_R01.FCStd'))
src.recompute()
machine={o.StepID:o.Shape.copy() for o in src.Objects if hasattr(o,'StepID')}
colors={o.StepID:o.Tint for o in src.Objects if hasattr(o,'StepID')}
assert len(machine)==514
post=placed(machine['02_Left'],world.inverse())
App.closeDocument(src.Name)
d=App.newDocument('TinyBee')
parts={}
printable=[]
def group(label):
    o=d.addObject('App::DocumentObjectGroup','Unit')
    o.Label=label
    return o
shell=group('01  Корпус PETG')
mount=group('02  Крепление к левой стойке')
board=group('03  TinyBee и TMC2209 · габариты')
cool=group('04  Фильтр и вентилятор')
fix=group('05  Метизы')
ref=group('06  Стойка · только для примерки')
teal='#087572';dark='#233546';silver='#bbc8cc';brass='#cc923f'
def feature(s,label):
    o=d.addObject('Part::Feature','Piece')
    o.Shape=s
    o.Label=label
    return o
def add(label,shape,color,g,printed=False):
    o=feature(shape,label) if hasattr(shape,'Solids') else shape
    o.Label=label
    for key,val in [('Tint',color),('ModuleID',label)]:
        o.addProperty('App::PropertyString',key,'PCB160')
        setattr(o,key,val)
    g.addObject(o)
    parts[label]=o
    if printed:printable.append(label)
    return o
def drill(s,rows,tag):
    """Native FreeCAD cylinders for adjustable drilling patterns."""
    base=feature(s,tag+' · основа') if hasattr(s,'Solids') else s
    tools=[]
    for i,(u,v,w,dia,t) in enumerate(rows):
        c=d.addObject('Part::Cylinder','Drill')
        c.Label=f'{tag} · {i+1} · Ø{dia}'
        c.Placement=App.Placement(V(u,v,w),App.Rotation())
        c.Radius=dia/2
        c.Height=t
        tools.append(c)
    tool=d.addObject('Part::Compound','Bores')
    tool.Links=tools
    tool.Label=tag+' · отверстия'
    res=d.addObject('Part::Cut','Cut')
    res.Base=base
    res.Tool=tool
    res.Refine=True
    res.Label=tag+' · обработка'
    return res
def fastener(name,u,v,w,M,L):
    # ISO 4762, bearing plane w. Shaft points toward decreasing w.
    shank=cyl(u,v,w-L,M-.08,L)
    cap=cyl(u,v,w,{3:5.5,4:7}[M],M)
    s=cap.fuse(shank).cut(hexagon(u,v,w+M*.45,{3:2.5,4:3}[M],M))
    return add(name,s,silver,fix)
def washer(name,u,v,w,od=9):
    add(name,ring(u,v,w,od,.8,4.3),silver,fix)
def nut(name,u,v,w):
    add(name,hexagon(u,v,w,7,3.2).cut(cyl(u,v,w-1,4,6)),silver,fix)

# Plate footprint and V1.x mounting pattern, 4 mm from each edge.
pcbxy=[(u,v) for u in (28,130) for v in (18,94)]
posts=[(8,8),(162,8),(8,120),(162,120)]
mountxy=[(142,16),(94,24),(50,99)]
fanxy=[(u,v) for u in (35,85) for v in (61,111)]
def tray():
    base=cut(box(0,0,0,170,128,64,9),box(3.2,3.2,4,163.6,121.6,62,5.8))
    # Front access to the board connectors, two separate rear looms.
    openings=[box(u-a/2,-1,10,a,6,13,2,1) for u,a in ((51.71,20),(78.85,24))]
    openings.extend(box(-1,v-10,18,6,20,17,2,0) for v in (32,103))
    # Narrow horizontal bridges when printed rear down.
    openings.extend(box(16+i*8,-1,28,5,6,28,2,1) for i in range(18))
    base=cut(base,*openings)
    base=fuse(base,*[cyl(x,y,3.5,12,60.5) for x,y in posts],
              *[cyl(x,y,3.5,7.6,8.5) for x,y in pcbxy])
    for v in (32,103):
        cleat=cut(box(6,v-6,3,14,12,15,2),box(10,v-7,10,6,14,4,1,1))
        base=fuse(base,cleat)
    base=drill(base,[(x,y,-1,4.6,6) for x,y in mountxy],'Стойка M4')
    base=drill(base,[(x,y,3,10,2) for x,y in mountxy],'Шайба M4')
    # M3 short heat-set inserts, pilot to be qualified on a test coupon.
    base=drill(base,[(x,y,5.5,4.1,8) for x,y in pcbxy],'Плата M3')
    base=drill(base,[(x,y,56.5,4.1,9) for x,y in posts],'Крышка M3')
    add('01_Tray',base,teal,shell,True)
    for k,(sites,h,L) in enumerate([(pcbxy,12,6),(posts,64,8)]):
        for i,(u,v) in enumerate(sites):
            name=('PCB_' if k==0 else 'Lid_')+str(i+1)
            add('Insert_'+name,ring(u,v,h-4,4.1,4,3),brass,fix)
            if k==0:add('Nylon_'+name,ring(u,v,13.6,6,.5,3.2),'#ddd5c5',fix)
            fastener(name,u,v,14.1 if k==0 else 67,3,L)

def inlay(triangle):
    # Move each edge inward by 0.7 mm using the triangle incenter.
    a,b,c=[V(110-y,z-20,0) for y,z in triangle]
    weights=[(b-c).Length,(a-c).Length,(a-b).Length]
    centre=(a*weights[0]+b*weights[1]+c*weights[2])/sum(weights)
    radius=(b-a).cross(c-a).Length/sum(weights)
    pts=[centre+(v-centre)*(1-.7/radius) for v in (a,b,c)]
    return prism([(p.x,p.y) for p in pts],-7,3.25,4.3)

def bracket():
    windows=[[(-58,26),(-18,66),(-18,26)],[(0,26),(0,84),(58,26)],[(14,98),(77,158),(77,35)]]
    for k,(u,v,a,b,depth,thick,floor,sites) in enumerate([
            (44,2,124,34,66,8,4,mountxy[:2]),(12,91,74,26,58,6,3,mountxy[2:])]):
        # Trim keys short of the exposed outer edges. Rear plates clear X/Z slide.
        key=box(u,v,-4,a,b,4,3)
        clip=box(u+1,v+1,-8,a-2,b-2,5)
        key=fuse(key,*[inlay(t).common(clip) for t in (windows[:2] if not k else windows[2:])])
        key=drill(key,[(x,y,-8,4.6,10) for x,y in sites],'Ключ M4')
        tie=box(u,v,-depth-thick,a,b,thick,3)
        # Clear both 2040 profiles above machine Z=123. Retain the full lower bearing land.
        if k:tie=cut(tie,box(8,103,-66,84,20,5,1))
        tie=drill(tie,[(x,y,-depth-thick-1,4.6,thick+2) for x,y in sites],'Прижим M4')
        tie=drill(tie,[(x,y,-depth-thick-1,14,thick-floor+1) for x,y in sites],'Гнездо ключа')
        add(['04_Key_low','05_Key_high'][k],key,dark,mount,True)
        add(['06_Bar_low','07_Bar_high'][k],tie,teal,mount,True)
        for x,y in sites:
            name='Post_'+str(x)
            washer('Outer_'+name,x,y,3)
            fastener(name,x,y,3.8,4,70 if k else 80)
            washer('Inner_'+name,x,y,-depth-floor-.8)
            nut('Nut_'+name,x,y,-depth-floor-4)
    add('Reference_Left',post,'#0b625f',ref)

def lid():
    lid=cut(box(0,0,64,170,128,3,9),cyl(60,86,63,56,5))
    # Structural cross supporting the filter out of reach of the rotor.
    lid=fuse(lid,box(31,84.8,64,58,2.4,3),box(58.8,57,64,2.4,58,3))
    # Recessed chevrons, no extra through holes in the enclosure.
    for i in range(3):
        x=108+12*i
        lid=cut(lid,prism([(x,69),(x+6,69),(x+18,100),(x+12,100)],66.4,1))
    lid=drill(lid,[(u,v,63,3.5,5) for u,v in posts],'Крепёж крышки')
    lid=drill(lid,[(u,v,63,4.5,5) for u,v in fanxy],'Сетка 50')
    add('02_Lid',lid,dark,shell,True)
    rim=cut(box(27,53,67,66,66,4.4,7),cyl(60,86,66,59,3))
    holes=[]
    for j in range(-5,6):
        for i in range(-5,6):
            dx=(i+.5*(j%2))*7
            dy=j*7*math.sqrt(3)/2
            if math.hypot(dx,dy)>26:continue
            h=hexagon(60+dx,86+dy,68,5.5,5)
            h.rotate(V(60+dx,86+dy,0),Z,30)
            holes.append(h)
    rim=cut(rim,*holes)
    rim=drill(rim,[(u,v,66,4.5,7) for u,v in fanxy],'Крепёж решётки')
    add('03_Grille',rim,teal,shell,True)
    add('Filter_58',cyl(60,86,67,58,2),'#465461',cool)
    fan=cut(box(30,56,49,60,60,15,4),cyl(60,86,48,56,17),
            *[cyl(u,v,48,4.5,17) for u,v in fanxy])
    add('Fan_6015',fan,'#141d28',cool)
    add('Fan_hub',cyl(60,86,50,24,13),'#283849',cool)
    for i,(u,v) in enumerate(fanxy):
        fastener('Fan_screw_'+str(i),u,v,72.2,4,30)
        washer('Fan_face_'+str(i),u,v,71.4)
        washer('Fan_back_'+str(i),u,v,48.2)
        nut('Fan_nut_'+str(i),u,v,45)
    return len(holes)

def pcb():
    base=cut(box(24,14,12,110,84,1.6,1.2),*[cyl(x,y,11,3.2,4) for x,y in pcbxy])
    add('MKS_TinyBee_V1',base,'#1c3442',board)
    def comp(name,u,v,w,a,b,h,col):
        add(name,box(u,v,w,a,b,h),col,board)
    for i in range(5):
        x=36.3+i*21.35
        comp('Socket'+str(i),x-9.5,74,13.6,19,16,8,'#202732')
        if i<3:
            comp('TMC2209_'+str(i),x-9.5,74,21.6,19,16,1.6,'#a63244')
            sink=fuse(box(x-6,76,23.2,12,12,3),*[box(x-6+j*2.2,76,26,1,12,13.6) for j in range(6)])
            add('Radiator_'+str(i),sink,'#a9b5c2',board)
    for i in range(8):
        comp('Motor_'+str(i),32+i*11.85,91.4,13.6,10.6,6.6,10,
             ['#eeeeea','#eeeeea','#e79845','#0f6f7a','#176245','#282839','#282839','#a23e81'][i])
    comp('Terminals',24.3,22,13.6,12,43,15,'#2a8b68')
    comp('USB_C',47,12.5,13.6,9.4,9,4,silver)
    comp('SD',71.5,11.86,13.6,14.8,16,3,silver)
    comp('ESP32',92.5,15,13.6,18,25,4,silver)
    comp('Logic',76,46,13.6,33,12,4,'#151c25')
    comp('EXP',124.5,30,13.6,9,39,11,'#231e35')
    comp('Limits',111,42,13.6,11,25,9,'#276094')
    comp('Fuse',40,24,13.6,5,17,13,'#c38b3a')

tray()
bracket()
count=lid()
pcb()
d.recompute()
print('Parts',len(parts),'grille apertures',count,'total mm2',round(count*5.5**2*math.sqrt(3)/2))
for n,o in parts.items():
    assert not o.Shape.isNull() and o.isValid() and o.Shape.isValid() and len(o.Shape.Solids)==1,(n,o.State)
print('All bodies valid')
d.saveAs(str(out/'native.FCStd'))

import csv
log=[]
def report(*args):
    log.append(' '.join(map(str,args)))
    print(log[-1])
report('Bodies:',len(parts)-1,'+ 1 reference. All valid.')
report('Grille:',count,'apertures,',round(count*5.5**2*math.sqrt(3)/2),'mm2 before filter')
shapes={n:o.Shape for n,o in parts.items() if n!='Reference_Left'}
installed={n:placed(s,world) for n,s in shapes.items()}
assembly=Part.makeCompound(list(installed.values()))
print(assembly.optimalBoundingBox(False))
def check(a,b):
    if not a.BoundBox.intersect(b.BoundBox):return 0
    vol=a.common(b).Volume
    assert vol<.0001,(n,m,vol)
    return 1
total=0
for (n,a),(m,b) in itertools.combinations(shapes.items(),2):
    total+=check(a,b)
report('Module exact overlap checks:',total,'passed')
total=0
for m,b in machine.items():
    if not assembly.BoundBox.intersect(b.BoundBox):continue
    for n,a in installed.items():
        total+=check(a,b)
report('Module vs machine in reference pose:',total,'exact checks passed')
for n in printable:
    if n.startswith(('04','05','06','07')):
        s=shapes[n]
        delta=0.01 if 'Key' in n else -0.01
        area=placed(s,App.Placement(V(0,0,-delta),App.Rotation())).common(post).Volume/abs(delta)
        report(n,'contact area estimate mm2',round(area))
        assert area>100
base=root.parent/'t2c/z40/out'
rows=list(csv.DictReader((base/'parts.csv').open(encoding='utf-8-sig'),delimiter=';'))
xz={r['name'] for r in rows}|{n for n in machine if n.startswith('X_block')}
z={r['name'] for r in rows if int(r['moving'])}
y={a[0] for a in json.load(gzip.open(base/'2040/scene.json.gz'))[1] if a[2]=='Y'}|{'Pins001'}
print('missing moving',xz-machine.keys(),y-machine.keys(),len(xz),len(y))
assert xz|y<=machine.keys()
def bounds(s):
    b=s.optimalBoundingBox(False)
    return ((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
def gap(a,b,travel):
    return math.sqrt(sum(max(0,l-d-t,c-r-t)**2 for (l,r),(c,d),t in zip(a,b,travel)))
modulebb={n:bounds(s) for n,s in installed.items()}
for g in [xz,y]:
    pairs=[]
    # Subdivide at the shoulder so the bounding boxes retain the relief.
    shoulders=dict(modulebb)
    bar=installed['07_Bar_high']
    del shoulders['07_Bar_high']
    for i,(start,end) in enumerate([(0,123),(123,160)]):
        shoulders['07_Bar_high_'+str(i)]=bounds(bar.common(box(-200,0,start,100,140,end-start)))
    for m in sorted(g):
        bb=bounds(machine[m])
        motion=(90,0,20 if m in z else 0) if g==xz else (0,90,0)
        pairs.extend((gap(a,bb,motion),n,m) for n,a in shoulders.items())
    distance,n,m=min(pairs)
    report('Swept boxes','X +/-90 Z +/-20' if g==xz else 'Y +/-90',len(g),'bodies. Min gap >=',round(distance,3),'mm',n,m)
    assert distance>2.9
report('Modelled heatsink to fan outlet plane at w=49:',round(49-39.6,2),'mm')
report('Tray bolt cap to PCB underside:',round(12-7.8,2),'mm, underside parts and wires excluded')
# Use the tray base as a drill gauge with the same PCB bosses.
coupon=cut(shapes['01_Tray'].common(box(21,9,0,131,100,12,5)),box(35,32,-1,88,54,15,6))
assert len(coupon.Solids)==1
(out/'STL').mkdir(exist_ok=True)
for n in ['00_Fit']+sorted(printable):
    s=coupon.copy() if n=='00_Fit' else shapes[n].copy()
    if n[:2] not in ('00','01'):s.rotate(V(),V(1,0,0),180)
    b=s.optimalBoundingBox(False)
    s.translate(V(-b.XMin,-b.YMin,-b.ZMin))
    mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.03,AngularDeflection=.14,Relative=False)
    report(n,'STL',mesh.CountFacets,'triangles',round(s.Volume/1000,1),'cm3 solid',mesh.isSolid(),mesh.countComponents())
    assert mesh.isSolid() and mesh.countComponents()==1
    mesh.write(str(out/'STL'/(n+'.stl')))
def triangles(name,data,tints):
    with gzip.open(out/(name+'.json.gz'),'wt') as f:
        f.write('[')
        for i,(k,s) in enumerate(data.items()):
            vs,fs=s.tessellate(.09)
            if i:f.write(',')
            json.dump([k,tints[k],[[round(x,4) for x in v] for v in vs],fs],f,separators=(',',':'))
        f.write(']')
triangles('case',shapes,{n:o.Tint for n,o in parts.items()})
if '--reuse-machine' not in sys.argv:triangles('machine',machine,colors)
assembly.exportStep(str(out/'TinyBee.step'))
step=out/'TinyBee.step'
step.write_bytes(b'\n'.join(line.rstrip() for line in step.read_bytes().splitlines())+b'\n')
a=Part.read(str(step))
assert len(a.Solids)==len(installed) and a.isValid()
report('STEP readback:',len(a.Solids),'valid, installed coordinates')
(out/'check.log').write_text('\n'.join(log)+'\n')
