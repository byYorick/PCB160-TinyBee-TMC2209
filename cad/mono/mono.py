"""PCB160 R01 Mono. Parametric fit study in mm. Run from repository root."""
import os, runpy, sys, json, math, csv, tempfile
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
import cadquery as cq

here=Path(__file__).resolve().parent
root=here.parents[1]
out=here/'out'
stl=out/'STL'
stl.mkdir(exist_ok=True,parents=True)
V=cq.Vector
def box(x,y,z,w,d,h):
    return cq.Solid.makeBox(w,d,h,V(x-w/2,y-d/2,z))
def cyl(x,y,z,d,h,axis='Z'):
    return cq.Solid.makeCylinder(d/2,h,V(x,y,z),V(*{'Z':(0,0,1),'X':(1,0,0),'Y':(0,1,0)}[axis]))
def prism(axis,start,points,depth,r=0):
    plane={'X':'YZ','Y':'XZ','Z':'XY'}[axis]
    origin={'X':(start,0,0),'Y':(0,start,0),'Z':(0,0,start)}[axis]
    w=cq.Workplane(plane,origin=origin).polyline(points).close().extrude(-depth if axis=='Y' else depth)
    if r:w=w.edges('|'+axis).fillet(r)
    return w.val()
def window(axis,start,pts,h,r=2):
    return prism(axis,start-1,pts,h+2,r)
def pair(s):
    return [s,s.mirror('YZ')]
def rounded(s,r=1):
    return s.fillet(r,s.Edges())
def head(x,y,z,axis='Z',d=11,h=5):
    a=cyl(x,y,z,d,h,axis)
    start=V(x,y,z)
    n=V(*{'Z':(0,0,1),'X':(1,0,0),'Y':(0,1,0)}[axis])
    hp=cq.Plane(origin=start+n*(h-2.2),normal=n)
    return a.cut(cq.Workplane(hp).polygon(6,d*.49).extrude(3).val())
def sleeve(x,y,z,D,d,h):
    return cyl(x,y,z,D,h).cut(cyl(x,y,z-1,d,h+2))
asm=cq.Assembly(name='PCB160_MONO')
color={'petg':'#096764','bright':'#0c807b','metal':'#c9d0d6','alu':'#9baaba','bolt':'#d1d8dd','dark':'#27303a','shadow':'#121820','red':'#df382a','yellow':'#ffbd13','stock':'#c67c52'}
parts={};mesh=[];printed=[];raw={};groups={}
def add(name,s,m,g='body'):
    assert name not in parts and s.isValid() and s.Volume()>0, name
    parts[name]=s
    groups[name]=g
    asm.add(s,name=name,color=cq.Color(color[m]))
    vs,fs=s.tessellate(.08,.16)
    mesh.append([name,m,g,[p.toTuple() for p in vs],fs])

# R01 datum. 280 mm square shifted 54 mm towards the portal, not scaled.
outline=[(-140,-86),(140,-86),(140,194),(-140,194)]
base=prism('Z',0,outline,16,6)
def hole(x,y,d,h=18):return cyl(x,y,-1,d,h)
# Diagonal closed ribs on first layer, all openings go through. No roofs over the XY pockets.
cut=[]
for a,b in [(-74,-10),(10,95),(146,183)]:
    for s in (-1,1):
        cut.append(window('Z',0,[(s*5,a),(s*56,a),(s*56,b-12)],16,2.3))
        cut.append(window('Z',0,[(s*5,a+12),(s*5,b),(s*56,b)],16,2.3))
for s in (-1,1):
    for j in range(9):
        x1,x2=(88,106) if j%2 else (106,88)
        yy=-75+j*26
        cut.append(window('Z',0,[(s*x1,yy),(s*x1,yy+34),(s*x2,yy+17)],16,1.8))
    for x in [s*72]:
        for yy in [-64,0,122]:cut.append(hole(x,yy,16.6))
    cut.append(hole(s*26,115,5.6))
    cut.append(hole(s*126,-6,6.6))
    cut.append(hole(s*126,60,6.6))
    # base fixings set below natural triangular truss openings
    cut.append(window('Z',0,[(s*43,107),(s*56,107),(s*56,135),(s*43,135)],16,3))
base=base.cut(*cut)
# Triangles close at slopes >= 45 degrees to the bed. All section widening is at the foot.
tower=prism('X',112,[(-34,14),(194,14),(194,175),(187,181.8),(152,181.8),
                       (149,178),(149,116),(-34,25)],28,1.8)
for tri in [[(-22,16),(14,16),(-4,34)],[(22,16),(85,16),(53,48)],
            [(90,16),(155,16),(155,87)],[(63,52),(86,29),(86,75)]]:
    tower=tower.cut(window('X',112,tri,28,2.3))
# Top of windows stays below the outer slope. A broad web remains for load transfer.
frame=base.fuse(tower,tower.mirror('YZ')).clean()
# Clearance for 20 x 30 mm aluminium columns and the panel stop.
cores=[box(x,174,-1,20.6,30.6,186) for x in [-126,126]]
frame=frame.cut(*cores,hole(122,-60,22.5))
# Bolt access through the foot. Through the side support windows only.
for x in (-126,126):
    for yy in (-6,60):
        frame=frame.cut(cyl(x,yy,-1,6.6,23))
assert frame.isValid() and len(frame.Solids())==1
name='PCB160_Mono_280'
add(name,frame,'petg')
piece=frame.translate((140,86,0))
path=stl/(name+'.stl')
piece.exportStl(str(path),tolerance=.025,angularTolerance=.11)
a=np.fromfile(path,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
edges=Counter((tuple(t[i]),tuple(t[(i+1)%3])) for t in a for i in range(3))
assert all(cnt==1 and edges[(v,u)]==1 for (u,v),cnt in edges.items()),'Non-manifold edge'
assert np.linalg.det(a).sum()>0
verts,idx=np.unique(a.reshape(-1,3),axis=0,return_inverse=True)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
idx=idx.reshape(-1,3)
i=idx.flatten();j=np.roll(idx,1,axis=1).flatten()
graph=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(verts),)*2)
components=connected_components(graph,directed=False,return_labels=False)
extent=np.ptp(verts,axis=0)
assert components==1 and np.allclose(extent,[280,280,181.8],atol=.01) and abs(verts[:,2].min())<.001
assert np.all(extent[:2]+2*5<=300)
print('STL',components,'component, watertight;',extent.round(3),'mm;',len(a),'triangles')
print('Brim 5 mm -> 290 x 290, residual border on nominal bed = 5 mm/edge')
print('Volume cm3',round(frame.Volume()/1000,2))
fn=out/(name+'.step')
cq.exporters.export(piece,str(fn))
p,=cq.importers.importStep(str(fn)).solids().vals()
assert p.isValid() and abs(p.Volume()/frame.Volume()-1)<1e-5
(out/'part.json').write_text(json.dumps([color,mesh]))
with (out/'print.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['STL','шт','X','Y','Z','см3','см2'])
    w.writerow([name,1,280,280,181.8,round(frame.Volume()/1000,3),round(frame.Area()/100,2)])
if os.getenv('PART_ONLY'):sys.exit()
# R01 mechanical interfaces. Generate upstream Y in isolation. Exclude the old grid and short fasteners.
with tempfile.TemporaryDirectory() as d:
    os.environ.update(PCB='160',OUT=d)
    y=runpy.run_path(str(root/'model.py'))
    os.environ.pop('OUT')
color.update(y['colors'])
color.update(teal='#106b68',mount='#125854',steel='#c4ccd1',rail='#a2acb6',copper='#ca8053',ivory='#eee5d3')
for n,s in y['geometry'].items():
    if n not in ('01_Frame','M5_mount','M5_nuts','Profile_bolts'):
        _,m,g,*_=next(b for b in y['visual'] if b[0]==n)
        add(n,s,m,'Y' if g else 'Yfixed')


# An independent metal nose ties the two overhanging Y profiles to the support.
nose=box(0,-122,0,176,36,16)
plate=box(0,22,-10,280,344,10)
for x in [-72,72]:
    for yy in [-122,-64,0,122]:
        plate=plate.cut(cyl(x,yy,-11,5.6,12),cyl(x,yy,-11,11,7))
        if yy==-122:nose=nose.cut(hole(x,yy,5.6))
        else:add('Bushing_%d_%d'%(x,yy),sleeve(x,yy,0,16,5.6,16),'metal')
        add('Railbolt_%d_%d'%(x,yy),cyl(x,yy,-4,5,25).fuse(cyl(x,yy,-9,9,5)),'bolt')
for x,yy in [(-18,-128),(18,-128),(-26,115),(26,115)]:
    if yy<0:nose=nose.cut(hole(x,yy,5.6))
    plate=plate.cut(cyl(x,yy,-11,5.6,12))
    add('Drivebolt_%d_%d'%(x,yy),cyl(x,yy,-7,5,30).fuse(head(x,yy,23,d=9,h=5)),'bolt')
beam=box(0,174,182,380,40,80).cut(box(0,174,185,382,34,74))
for x in [-126,126]:
    post=box(x,174,0,20,30,182).cut(box(x,174,-1,16,26,184))
    add('Post'+str(x),post,'alu')
    plate=plate.cut(cyl(x,174,-11,8.6,12))
    beam=beam.cut(cyl(x,174,181,12.4,82))
    add('Bush'+str(x),sleeve(x,174,182,12,8.6,80),'metal')
    add('Tie'+str(x),cyl(x,174,-10,8,272).fuse(head(x,174,262,d=15,h=7)),'bolt')
    for yy in [-6,60]:
        plate=plate.cut(cyl(x,yy,-11,6.6,12))
        add('Footbolt_%d_%d'%(x,yy),cyl(x,yy,-10,6,26).fuse(head(x,yy,16,d=11,h=4)),'bolt')
plate=plate.cut(cyl(122,-60,-11,30,12))
add('Subplate',plate,'alu')
add('Bridge',nose,'metal')
add('Beam',beam,'metal')
# Emergency button external envelope. Confirm the contact block separately.
add('Ring',cyl(122,-60,16,35,4),'yellow')
add('Stem',cyl(122,-60,20,19,12),'shadow')
add('Button',rounded(cyl(122,-60,32,34,14),3),'red')
# Reuse R01 envelopes, independent of R02.
import contextlib,io
with contextlib.redirect_stdout(io.StringIO()):
    r=runpy.run_path(str(root/'cad/layout.py'))
for k,(s,_) in r['pieces'].items():
    if k.startswith(('Support_','Beam_','Post_')):continue
    if k=='Backplate':s=box(0,135,120,110,12,204)
    stat=k.startswith('X_guide')
    mat=('rail' if stat else 'metal' if k in ['Backplate','D52_assumed','Clamp_assumed','Z_slide','Frontplate','Neck_limit'] else
         'bright' if k.startswith('X_block') else 'dark' if k in ['Fan_limit','Z_drive_upper_limit','ER11_limit'] else 'alu')
    add(k,s,mat,'Xfixed' if stat else 'XZ')
print('Baseline upper bodies from R01')
# Mesh scene before expensive checks.
(out/'scene.json').write_text(json.dumps([color,mesh],separators=(',',':')))
def overlap(a,b):
    return min(min(getattr(a,k+'max'),getattr(b,k+'max'))-max(getattr(a,k+'min'),getattr(b,k+'min')) for k in 'xyz')
bounds={k:s.BoundingBox() for k,s in parts.items()}
bad=[];tests=0
for a,b in combinations(parts,2):
    if overlap(bounds[a],bounds[b])<1e-4:continue
    tests+=1
    v=parts[a].intersect(parts[b]).Volume()
    if v>.0001:
        print('INTERFERENCE',a,b,v,flush=True);bad.append((a,b))
print('Centre pose exact tests',tests,'interferences',bad,flush=True)
assert not bad

# Continuous swept AABBs tested by exact B-rep common volume against the new contours.
# All clearance-critical moving subparts are checked independently.
tests=0
for k,g in groups.items():
    if g not in ('Y','XZ'):continue
    dx,dy=(90,0) if g=='XZ' else (0,90)
    dz=20 if k in ['Z_slide','Frontplate','Clamp_assumed','D52_assumed','Neck_limit','Fan_limit','ER11_limit','Cutter'] else 0
    for obj in parts[k].Solids():
        b=obj.BoundingBox()
        hull=box((b.xmax+b.xmin)/2,(b.ymax+b.ymin)/2,b.zmin-dz,b.xlen+2*dx,b.ylen+2*dy,b.zlen+2*dz)
        for key,grp in groups.items():
            if grp!='body' or overlap(hull.BoundingBox(),bounds[key])<.0001:continue
            tests+=1
            common=hull.intersect(parts[key]).Volume()
            if common>.0001:print('SWEEP FAILURE',k,key,common)
            assert common<.0001
print('Sweeps Y +/-90, X +/-90, Z +/-20 vs frame: OK, B-rep tests after culling',tests)
print('Not a cutter/stock, wiring, limit switches, spindle or toolpath test.')
fn=out/'PCB160_Mono_layout.step'
asm.export(str(fn))
re=cq.importers.importStep(str(fn)).solids().vals()
assert all(b.isValid() for b in re) and len(re)==sum(len(o.Solids()) for o in parts.values())
print('Assembly STEP valid solids',len(re))
