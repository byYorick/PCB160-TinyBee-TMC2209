"""PCB160 cable management option for R01 CYD with top E-stop."""
from pathlib import Path
import math, json, itertools, gzip, csv, sys
import FreeCAD as App, Part, Spreadsheet
D=Path(__file__).resolve().parent
O=D/'out'
(O/'STL').mkdir(exist_ok=True,parents=True)
PCB160_BUILD=True
exec((D/'PCB160_Chain.FCMacro').read_text(encoding='utf8'))
import MeshPart, z2020
teal='#087572';dark='#233546';metal='#bdc9d2';brass='#cf963d'
def cyl(x,y,z,d,t):return Part.makeCylinder(d/2,t,V(x,y,z))
def ring(x,y,z,d,t,b):return cyl(x,y,z,d,t).cut(cyl(x,y,z-1,b,t+2))
def cut(s,*a):return s.cut(list(a)).removeSplitter()
def fuse(s,*a):return s.fuse(list(a)).removeSplitter()
def bolt(x,y,z,m,l):
    h={3:5.5,4:7,5:8.5}[m]
    af={3:2.5,4:3,5:4}[m]
    p=poly([V(x+af/math.sqrt(3)*math.cos(i*math.pi/3),y+af/math.sqrt(3)*math.sin(i*math.pi/3),z+.45*m) for i in range(6)])
    return cut(cyl(x,y,z,h,m).fuse(cyl(x,y,z-l,m-.06,l)),Part.Face(p).extrude(Z*m))
def add(n,s,c,group='Fixed'):fixed[n]=(s,c,group)
fixed={}
log=[]
def report(*line):
    log.append(' '.join(map(str,line)))
    print(log[-1])
# Split rail support; M4 slot screws are recessed under the carrier.
for hand,(x,w,holes) in enumerate([(-174,180,(-145,-36)),(6.4,169.6,(36,145))]):
    # A rotating link corner dips by up to 0.78 below its tangent.
    seat_z=309.5 if hand else 310.5
    floor=box(x,99,302,w,64,11.5 if hand else 13)
    for u in holes:
        floor=cut(floor,cyl(u,108,301,4.6,15),cyl(u,108,seat_z,9,6))
        add('Slot_M4x14_'+str(u),bolt(u,108,seat_z,4,14),metal)
        nut=yz(u-5,10,[(103.25,299.8),(112.75,299.8),(112.75,298),(110.25,295.5),(105.75,295.5),(103.25,298)])
        add('SlotNut_'+str(u),cut(nut,cyl(u,108,294,4,8)),metal)
    if hand==0:
        # Keep tails seated above support. Two pairs of side-access strap slots.
        for u in (-136,-55):
            rest=box(u-6,120,314,12,39,11)
            for _,y,d,_,_ in LINES:
                rest=cut(rest,Part.makeCylinder(d/2+.5,16,V(u-8,y,325),V(1,0,0)))
            rest=cut(rest,box(u-2.5,119,316,5,41,2.4))
            floor=fuse(floor,rest)
    else:
        floor=fuse(floor,box(x,99,313,w,3,7),box(x,161,313,w,2,7))
    add(['01_Fixed','02_Run'][hand],floor,teal)
# Uncounterbored A09. Side fence straddles the plate against rotation.
arm=yz(24,16,[(37,348),(163,348),(163,415),(115,415),(87,358),(37,358)])
arm=cut(arm,yz(23,18,[(98,358),(155,358),(155,405),(121,405)]),cyl(32,65,347,8.4,14))
arm=fuse(arm,box(39,37,348,5,46,10),box(40.2,37,341,3.8,46,8))
add('Bush_M5',ring(32,65,348,8,10,5.3),metal,'Arm')
add('03_Arm',arm,teal,'Arm')
# Two reference end feet, screws under the cables. Cable tie seats at ends.
for n,start,z,g in [('01_Fixed',-16,315,'Fixed'),('03_Arm',24,415,'Arm')]:
    foot=box(start,119,z,16,40,4)
    for yy in (123,155):
        x=start+8
        seat,c,t=fixed[n]
        fixed[n]=(cut(seat,cyl(x,yy,z-8,4.1,10)),c,t)
        foot=cut(foot,cyl(x,yy,z-1,3.5,7),cyl(x,yy,z+.8,6,6))
        add(g+'_Insert_'+str(yy),ring(x,yy,z-5,4.1,5,3),brass,g)
        add(g+'_M3x6_'+str(yy),bolt(x,yy,z+.8,3,6),metal,g)
    add(g+'_Foot',foot,dark,g)
# Native reference assembly and independent motion groups.
doc=App.openDocument(str(D.parent/'cyd/out/PCB160_With_CYD.FCStd'))
z2020.relocate(doc)
context={o.StepID:o.Shape.copy() for o in doc.Objects if hasattr(o,'StepID')}
for group in [doc.TinyBee,doc.TouchPanel,doc.Emergency]:
    for o in group.Group:context[o.Label]=o.Shape.copy()
assert len(context)==645 and 'A12' not in context,len(context)
before=set(context)|{'A12'}  # suppress both previous plate meshes
z2020.build(context,add,bolt,box,cyl,ring,cut,metal)
replaced=before-set(context)
assert len(replaced)==39
App.closeDocument(doc.Name)
rows=list(csv.DictReader((D.parent/'t2c/z40/out/parts.csv').open(encoding='utf-8-sig'),delimiter=';'))
xs={r['name'] for r in rows}|{n for n in context if n.startswith('X_block')}
zs={r['name'] for r in rows if int(r['moving'])}
ys={a[0] for a in json.load(gzip.open(D.parent/'t2c/z40/out/2040/scene.json.gz'))[1] if a[2]=='Y'}|{'Pins001'}
def translate(s,x=0,z=0):
    a=s.copy();a.translate(V(x,0,z));return a
def model(q,dz):
    return {**{n:(translate(s,q) if g in ('Arm','Z40') else s,c,g) for n,(s,c,g) in fixed.items()},**generate(q,dz)}
def scene(q,dz):
    return {n:(translate(s,q,dz if n in zs else 0) if n in xs else s) for n,s in context.items()}
def verify(items,ref):
    # Skip empty boxes and narrow-phase test all remaining pairs.
    bodies={n:s for n,(s,c,g) in items.items()}
    for n,s in bodies.items():assert s.isValid() and len(s.Solids)==1,n
    pairs=itertools.chain(itertools.product(bodies.items(),ref.items()),itertools.combinations(bodies.items(),2))
    hits=[];num=0
    bounds={n:s.optimalBoundingBox(False) for n,s in {**ref,**bodies}.items()}
    for (n,a),(m,b) in pairs:
        if not bounds[n].intersect(bounds[m]):continue

        num+=1
        vol=a.common(b).Volume
        if vol>.0001:
            print('CLASH',n,m,vol)
            hits.append((n,m))
    assert not hits,hits
    return num
parts=model(0,0)
report('Home',len(parts),'route components vs',len(context),'bodies. Exact checks',verify(parts,context))
def export(items):
    for n,(s,c,g) in items.items():
        if not n.startswith(('01_','02_','03_')):continue
        a=s.copy()
        if n.startswith('03'):a.rotate(V(),V(0,1,0),90)
        b=a.optimalBoundingBox(False)
        a.translate(V(-b.XMin,-b.YMin,-b.ZMin))
        mesh=MeshPart.meshFromShape(Shape=a,LinearDeflection=.03,AngularDeflection=.14,Relative=False)
        assert mesh.isSolid() and mesh.countComponents()==1,n
        mesh.write(str(O/'STL'/(n+'.stl')))
        report(n,'closed, mm',*(round(x,2) for x in [b.XLength,b.YLength,b.ZLength]),'solid cm3',round(s.Volume/1000,2))
    dest=O/'Head_chain.step'
    Part.makeCompound([s for s,c,g in items.values()]).exportStep(str(dest))
    dest.write_bytes(b'\n'.join(l.rstrip() for l in dest.read_bytes().splitlines())+b'\n')
    step=Part.read(str(dest))
    assert step.isValid() and len(step.Solids)==len(items)
    report('STEP round-trip',len(step.Solids),'valid')
    native=App.newDocument('Cable')
    for n,(s,c,g) in items.items():
        o=native.addObject('Part::Feature','Item')
        o.Label=n;o.Shape=s
        for key,value in [('Tint',c),('RouteID',n),('Section',g)]:
            o.addProperty('App::PropertyString',key,'Cable')
            setattr(o,key,value)
    native.recompute()
    native.saveAs(str(O/'native.FCStd'))
    App.closeDocument(native.Name)
def meshes(name,objects):
    with gzip.open(O/(name+'.json.gz'),'wt') as f:
        f.write('[')
        for i,(n,(s,c,g)) in enumerate(objects.items()):
            vs,fs=s.tessellate(.16)
            if i:f.write(',')
            json.dump([n,c,[[round(x,4) for x in v] for v in vs],fs],f,separators=(',',':'))
        f.write(']')
if '--check' not in sys.argv:
    (O/'replaced.json.gz').write_bytes(gzip.compress(json.dumps(sorted(replaced)).encode()))
    export(parts)
    zparts={n:s for n,s in context.items() if n in {r['name'] for r in rows}}
    zparts.update({n:s for n,(s,c,g) in parts.items() if g=='Z40' or n in ('03_Arm','Bush_M5')})
    for name,subset in [('Z40_Solid',zparts)]+[(n,{n:parts[n][0]}) for n in [*z2020.plates,'A02L','A01']]:
        dest=O/(name+'.step')
        Part.makeCompound(list(subset.values())).exportStep(str(dest))
        dest.write_bytes(b'\n'.join(l.rstrip() for l in dest.read_bytes().splitlines())+b'\n')
        check=Part.read(str(dest))
        assert check.isValid() and len(check.Solids)==len(subset)
        report(name,len(subset),'STEP valid')
    meshes('z40',{n:(s,parts[n][1] if n in parts else '#bccad2','Z40') for n,s in zparts.items()})
    meshes('route',parts)
    for q in (-90,90):meshes('route'+str(q),model(q,0))
    (O/'motion.json.gz').write_bytes(gzip.compress(json.dumps(sorted(xs)).encode()))
def motion_tests():
    lengths=[]
    for k,(n,y,d,c,start) in enumerate(LINES):
        a,b,e=path(k,0,0)
        mm=[sum(piece.Length for piece in w) for w in [a,b,e]]
        lengths.append(sum(mm))
        report(n,'OD',d,'sections and total mm',*[round(l,1) for l in mm+[sum(mm)]])
    # Analytic envelopes over continuous travel for the lower runs and the table.
    # All parts below Z=302 except in the extrusion slots are on the far left.
    table=max(context[n].optimalBoundingBox(False).ZMax for n in ys)
    tmin=min(context[n].optimalBoundingBox(False).XMin for n in ys)
    assert tmin>-200 and table<110
    report('Y swept bounds',len(ys),'bodies: highest Z',table,'leftmost X',tmin)
    for q in range(-90,91):
        lo,hi=carrier(q)
        assert min(lo,hi)>=25 and abs(lo+hi+math.pi*R-L)<1e-6
        for dz in (-20,0,20):
            for k in range(4):
                length=sum(e.Length for section in path(k,q,dz) for e in section)
                assert abs(length-lengths[k])<.001
    report('Constant cable lengths: 181 X positions x 3 Z positions within 0.001 mm')
    for q,dz in itertools.product([-90,0,90],[-20,0,20]):
        if q==dz==0:continue
        p=model(q,dz)
        logical=scene(q,dz)
        # Keep individual cable route edges separated for bounding-box screening.
        for k,(n,y,d,c,_) in enumerate(LINES):
            p.pop('Wire_'+n)
            for i,edges in enumerate(path(k,q,dz)):
                # Separate the long vertical inlet from the traverse to the fixed flange.
                groups=[edges[:-1],edges[-1:]] if i==0 else [edges]
                for j,run in enumerate(groups):
                    p[f'Wire_{n}_{i}_{j}']=(sweep(run,d),c,'Wires')
        report('X',q,'Z',dz,'exact interference checks',verify(p,logical))
    report('Geometry only. Connectors, cable stiffness, hoses, tie installation and load tests pending.')
if '--quick' not in sys.argv:
    motion_tests()
    (O/'check.log').write_text('\n'.join(log)+'\n')
