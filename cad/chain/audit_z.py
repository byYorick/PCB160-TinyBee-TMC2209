"""Check actual Z solids and screw extensions in the saved derivative, not renderer meshes."""
import csv, itertools, math
from plates import taps
from pathlib import Path
import FreeCAD as App, Part, Spreadsheet
root=Path(__file__).resolve().parent
doc=App.openDocument(str(root/'out/PCB160_Chain.FCStd'))
doc.recompute()
rows=list(csv.DictReader((root.parent/'t2c/z40/out/parts.csv').open(encoding='utf-8-sig'),delimiter=';'))
moving={r['name'] for r in rows if int(r['moving'])}
names={r['name'] for r in rows}
parts={o.StepID:o.Shape for o in doc.Objects if hasattr(o,'StepID') and o.StepID in names}
parts.update({o.RouteID:o.Shape for o in doc.Objects if getattr(o,'RouteID',None) and
              (o.RouteID in ('03_Arm','Bush_M5') or o.RouteID in
               {x.RouteID for x in doc.StandardZ.Group} or hasattr(o,'StepID'))})
assert len(parts)==140 and len(moving)==43,(len(parts),len(moving))
fixed=parts.keys()-moving
V=App.Vector
bounds=lambda s:s.optimalBoundingBox(False)
log=[]
def report(*line):
    log.append(' '.join(map(str,line)))
    print(log[-1])
# Check the actual counterbore depths, not only centres in the drill file.
assert 'A12' not in parts
plate=parts['A01']
assert len(plate.Solids)==1 and plate.isValid()
bb=bounds(plate)
assert all(abs(a-b)<.001 for a,b in zip((bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax),(-50,50,75,85,132,332)))
with (root/'out/Rear_plates.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.reader(f,delimiter=';'))[1:]
def surfaces(s):
    result=set()
    for face in s.Faces:
        a=face.Surface
        if not isinstance(a,Part.Cylinder):continue
        b=bounds(face)
        result.add(tuple(round(v,3) for v in (a.Center.x+50,a.Center.z-132,a.Radius*2,b.YMin,b.YMax)))
    return result
expected=set()
for r in rows:
    x,h=map(float,r[2:4])
    front=r[7]=='спереди'
    depth=float(r[9] or 0)
    if depth:
        lo,hi=(75,75+depth) if front else (85-depth,85)
        expected.add((x,h,float(r[8]),lo,hi))
    expected.add((x,h,float(r[5]),75+depth if front else 75,85 if front else 85-depth))
assert len(rows)==42 and len(expected)==82
for s in (plate,Part.read(str(root/'out/A01.step'))):
    assert len(s.Solids)==1 and surfaces(s)==expected,surfaces(s)^expected
report('A01 single 100 x 200 x 10, 42 centres, 40 counterbores checked in FreeCAD and STEP, aluminium mass g',round(plate.Volume*.0027,1))

# Assembly before the X rails are fitted. Fit X nut, rear screws for stops and
# support, then X blocks on transport inserts, finally attach the bars from behind.
trucks={o.StepID:o.Shape for o in doc.Objects if getattr(o,'StepID','').startswith('X_block_')}
assert len(trucks)==4
installed={'A01':plate}
checked=0
clearances=[]
for prefix,head,side,fitted in [
        ('travelnut_M',7,-1,['XN']),('stop_M',7,1,['A04_179','A04_265']),
        ('support_M',7,1,['A07']),('X_M3x10_',5.5,-1,list(trucks)),
        ('tie_M4x12_',7,1,['A02L','A02R'])]:
    for k in fitted:installed[k]=parts[k] if k in parts else trucks[k]
    for name,s in parts.items():
        if not name.startswith(prefix):continue
        b=bounds(s)
        y=b.YMax-4 if side==1 else b.YMin+(3 if head==5.5 else 4)
        # Entire head + 0.1 radial allowance swept outwards, including key.
        path=Part.makeCylinder(head/2+.1,120,V(b.Center.x,y,b.Center.z),V(0,side,0))
        for k,body in installed.items():
            if bounds(body).intersect(bounds(path)):
                assert path.common(body).Volume<.0001,(name,k)
            if prefix.startswith('tie') and k in trucks:
                clearances.append(path.distToShape(body)[0]+.1)
        installed[name]=s
        checked+=1
assert checked==40 and min(clearances)>.99
report('A01 assembly sequence, 40 screw head and driver paths, nearest M4 head to X truck mm',round(min(clearances),2))
def check(pairs):
    checks=0
    bb={n:bounds(s) for n,s in parts.items()}
    for a,b in pairs:
        if bb[a].intersect(bb[b]):
            checks+=1
            v=parts[a].common(parts[b]).Volume
            assert v<.0001,(a,b,v)
    return checks
report('Z solids',len(parts),'moving',len(moving))
report('Rigid sets, exact pairs',check(itertools.chain(itertools.combinations(fixed,2),itertools.combinations(moving,2))))
original={n:parts[n] for n in moving}
for z in (-24,-20,0,20,24):
    for n,s in original.items():
        parts[n]=s.copy()
        parts[n].translate(V(0,0,z))
    tests=check(itertools.product(fixed,moving))
    gap=min(parts['N01'].distToShape(parts[n])[0] for n in ['A04_179','A04_265'])
    assert abs(gap-(24-abs(z)))<1e-4
    report('Z',z,'exact pairs',tests,'minimum N01 to A04 mm',round(gap,3))
    if z==0:
        assert abs(bounds(parts['Hall_163']).YMin-bounds(parts['Magnet_163']).YMax-2)<.001
        report('Nominal Hall face gap 2 mm. Axial centre alignment at +/-22 mm')
        for n in ('A02L','A02R'):
            assert abs(parts[n].distToShape(parts['N01'])[0]-7)<.001
        report('N01 to A02 minimum 7 mm')
# Distances to the rail ends and a conservative drill-envelope check.
rail=bounds(parts['MGN12_L'])
trucks=[bounds(original[n]) for n in moving if n.startswith('MGN12H')]
gaps=(min(b.ZMin for b in trucks)-20-rail.ZMin,rail.ZMax-max(b.ZMax for b in trucks)-20)
assert min(gaps)>10
report('Outer trucks to rail ends at working limits mm',*[round(g,2) for g in gaps])
tools=[]
for p,axis,m,h in taps(32):
    # Cylindrical bounds conservatively include the drill tip at the limit.
    drill={3:2.5,4:3.3,5:4.2}[m]
    depth=13 if m!=5 or axis[2]==1 else 19
    tools.append(Part.makeCylinder(drill/2,depth,V(*p),V(*axis)))
assert len(tools)==15
min_dist=min(a.distToShape(b)[0] for a,b in itertools.combinations(tools,2))
assert min_dist>.74,min_dist
report('15 pilot holes, minimum separation at stated drill limits mm',round(min_dist,2))
# Probe the actual relief with the nominal outside diameter of each fastener shank.
for group,vector,m,targets,expect,count in [
    ('rail_M3',(0,1,0),3,['A02L','A02R'],3.5,14),('tie_M4',(0,-1,0),4,['A02L','A02R'],3.5,12),
    ('motor_M3',(0,0,1),3,['NEMA17'],2,4),('bridge_M5',(0,0,-1),5,['A02L','A02R'],5,2),
    ('Lower_M5',(0,0,1),5,['A02L','A02R'],2,2)]:
    tested=0
    for name,s in parts.items():
        if not name.startswith(group):continue
        axis=V(*vector)
        b=bounds(s)
        tip=b.Center+axis*((b.YLength if axis.y else b.ZLength)/2)
        def hits(length):
            ext=Part.makeCylinder((m-.06)/2,length,tip,axis)
            return any(ext.common(parts[n]).Volume>1e-5 for n in targets)
        assert not hits(expect-.01) and hits(expect+.01),name
        tested+=1
    assert tested==count
    report(group,count,'nominal tip margin mm',expect,'+1 mm', 'BOTTOMS' if expect<1 else 'clear')
# Area second moments of the CAD sections only. Not a complete assembly compliance model.
App.closeDocument(doc.Name)
old=App.openDocument(str(root.parent/'freecad/PCB160_R01.FCStd'))
stock=next(o.Shape for o in old.Objects if getattr(o,'StepID','')=='A02L')
for label,shape in [('2040_relief',stock),('20x20x200',parts['A02L'])]:
    cut=shape.common(Part.makeBox(60,40,1,V(-60,45,216)))
    # The relief in the reference 2040 leaves two narrow detached lips at this slice.
    bodies=cut.Solids
    assert len(bodies)==(3 if label=='2040_relief' else 1)
    area=sum(s.Volume for s in bodies)
    centre=sum((s.CenterOfMass*s.Volume for s in bodies),V())/area
    ix=sum(s.MatrixOfInertia.A11+s.Volume*((s.CenterOfMass.y-centre.y)**2-1/12) for s in bodies)
    iy=sum(s.MatrixOfInertia.A22+s.Volume*((s.CenterOfMass.x-centre.x)**2-1/12) for s in bodies)
    report(label,'section Z=216 mm, area mm2',round(area,2),'Ix, Iy mm4',round(ix,1),round(iy,1))
(root/'out/z40.log').write_text('\n'.join(log)+'\n')
App.closeDocument(old.Name)
