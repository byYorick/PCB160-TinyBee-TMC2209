"""PCB160 R01 Split. Parametric fit study in mm. Run from repository root."""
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
asm=cq.Assembly(name='PCB160_SPLIT')
color={'petg':'#096764','bright':'#0c807b','metal':'#c9d0d6','alu':'#9baaba','bolt':'#d1d8dd','dark':'#27303a','shadow':'#121820','red':'#df382a','yellow':'#ffbd13','stock':'#c67c52'}
parts={};mesh=[];printed=[];raw={};groups={}
def add(name,s,m,g='body'):
    assert name not in parts and s.isValid() and s.Volume()>0, name
    parts[name]=s
    groups[name]=g
    asm.add(s,name=name,color=cq.Color(color[m]))
    vs,fs=s.tessellate(.08,.16)
    mesh.append([name,m,g,[p.toTuple() for p in vs],fs])

# Chassis coordinates stay fixed to the R01 spindle datum. Units mm.
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def printable(name,s,dims):
    assert s.isValid() and len(s.Solids())==1
    b=s.BoundingBox()
    piece=s.translate((-b.xmin,-b.ymin,-b.zmin))
    file=stl/(name+'.stl')
    piece.exportStl(str(file),tolerance=.025,angularTolerance=.11)
    a=np.fromfile(file,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
    edges=Counter((tuple(t[i]),tuple(t[(i+1)%3])) for t in a for i in range(3))
    assert all(cnt==1 and edges[(v,u)]==1 for (u,v),cnt in edges.items()),name
    assert np.linalg.det(a).sum()>0
    vertices,idx=np.unique(a.reshape(-1,3),axis=0,return_inverse=True)
    idx=idx.reshape(-1,3)
    i=idx.flatten();j=np.roll(idx,1,axis=1).flatten()
    graph=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(vertices),)*2)
    assert connected_components(graph,directed=False,return_labels=False)==1
    ext=np.ptp(vertices,axis=0)
    assert np.allclose(ext,dims,atol=.02) and abs(vertices[:,2].min())<.001
    assert max(ext[:2])+10<300 and ext[2]<330
    print(name,'one watertight component',ext.round(3),'mm',len(a),'triangles',round(s.Volume()/1000,2),'cm3',flush=True)
    printed.append([name,1,*dims,round(s.Volume()/1000,3),round(s.Area()/100,2)])
    add(name,s,'petg' if name.startswith('01') else 'bright')
    fn=out/(name+'.step')
    cq.exporters.export(piece,str(fn))
    one,=cq.importers.importStep(str(fn)).solids().vals()
    assert one.isValid() and abs(one.Volume()/s.Volume()-1)<1e-5

# Single lower print. Full-depth openings and arched truss windows avoid long flat bridges.
base=prism('Z',-30,[(-140,-140),(140,-140),(140,140),(-140,140)],46,6)
cuts=[]
for s in [-1,1]:
    for lo,hi in [(-116,-9),(9,96)]:
        cuts.extend([window('Z',-30,[(s*5,lo),(s*56,lo),(s*56,hi-12)],46,3),
                     window('Z',-30,[(s*5,lo+12),(s*5,hi),(s*56,hi)],46,3)])
    # Keep intact islands under the Y rail bushings and around the emergency operator.
    ys=[-117,-37,43] if s<0 else [-74,-8,58]
    for lo in ys:
        hi=lo+(74 if s<0 else 60)
        cuts.extend([window('Z',-30,[(s*86,lo),(s*126,lo),(s*126,hi-13)],46,2.4),
                     window('Z',-30,[(s*86,lo+13),(s*86,hi),(s*126,hi)],46,2.4)])
    for yy in [-122,-39,39,122]:
        cuts.append(cyl(s*72,yy,-31,16.6,48))
    for xx,yy in [(18,-128),(26,115)]:
        cuts.append(cyl(s*xx,yy,-31,10.6,48))
    for i in range(6):
        yy=-74+34*i
        cuts.append(window('X',-141 if s<0 else 125,[(yy,-23),(yy+27,-23),(yy+13.5,4)],16,2))
    for left,right in [(26,59),(86,124)]:
        cuts.append(window('Y',-141,[(s*left,-23),(s*right,-23),(s*(left+right)/2,7)],26,2))
cuts.append(window('Y',-141,[(-11,-23),(11,-23),(0,5)],26,2))
# Contact block inserted from below. 5 mm panel lip, verify switch grip range.
cuts.extend([cyl(117,-100,-31,22.5,48),cyl(117,-100,-31,34,42)])
basefix=[(x,yy) for x in (-127,127) for yy in (-129,129)]
cuts.extend(cyl(x,yy,-31,10.6,48) for x,yy in basefix)
base=base.cut(*cuts).clean()
printable('01_Base',base,[280,280,46])

# Each post printed in a single piece, upright. Two continuous inclined ribs,
# connected at their lower and upper nodes. Pocket opens upwards.
outside=[(-80,-30),(200,-30),(200,181.8),(133,181.8),(119,168),
         (-13,16),(-72,16),(-80,8)]
right=prism('X',148,outside,54,3)
for pts in [[(-32,-13),(16,-13),(-8,11)],[(25,-13),(78,-13),(51,31)],
            [(86,-13),(142,-13),(142,53)],[(44,52),(78,8),(78,88)],
            [(88,10),(88,72),(137,124),(137,68)]]:
    right=right.cut(window('X',148,pts,54,2.5))
# Upper pocket and rounded inner corners. Retain a central cross-tie between the side ribs.
for a,b in [(0,63),(77,126)]:
    right=right.cut(prism('Z',17,[(162,a),(188,a),(188,b),(162,b)],180,4))
# Open saddle at the end of the X beam, integral with each post.
end=prism('X',194.4,[(144,147),(200,147),(200,252),(188,265),(154,265),(144,255)],7.6,3)
lip=prism('X',178,[(144,145),(153.6,145),(153.6,263),(144,255)],24,2)
right=right.fuse(end,lip).clean()
right=right.cut(window('X',194.4,[(153,193),(191,193),(183,244)],7.6,3))
# Cut the square pocket after merging the saddle. The tube runs metal-to-metal.
right=right.cut(box(173,174,-31,40.6,40.6,215))
anchors=[(161,-56,46),(189,-56,46),(161,119,17),(189,119,17)]
for x,yy,length in anchors:
    right=right.cut(cyl(x,yy,-31,10.6,length+2))
for z in [24,145]:right=right.cut(cyl(147,174,z,6.6,56,'X'))
right=right.clean()
left=right.mirror('YZ')
printable('02_Left',left,[54,280,295])
printable('03_Right',right,[54,280,295])
with (out/'print.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['STL','шт','X','Y','Z','см3','см2'])
    w.writerows(printed)
(out/'printed.json').write_text(json.dumps([color,mesh],separators=(',',':')))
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


# Common independent plate. All three printed pieces bear on it at Z=-30.
plate=prism('Z',-42,[(-142,-144),(142,-144),(202,-80),(202,200),(-202,200),(-202,-80)],12,4)
for x in [-72,72]:
    for yy in [-122,-39,39,122]:
        plate=plate.cut(cyl(x,yy,-43,5.6,14),cyl(x,yy,-43,11,8))
        add('Rail_bush_%d_%d'%(x,yy),sleeve(x,yy,-30,16,5.6,46),'metal')
        add('Rail_bolt_%d_%d'%(x,yy),cyl(x,yy,-35,5,57).fuse(cyl(x,yy,-40,9,5)),'bolt')
for x,yy in [(-18,-128),(18,-128),(-26,115),(26,115)]:
    plate=plate.cut(cyl(x,yy,-43,5.6,14))
    add('Drive_bush_%d_%d'%(x,yy),sleeve(x,yy,-30,10,5.6,46),'metal')
    add('Drive_bolt_%d_%d'%(x,yy),cyl(x,yy,-37,5,60).fuse(head(x,yy,23,d=9,h=5)),'bolt')
beam=box(0,174,182,388,40,80).cut(box(0,174,185,390,34,74))
for side in [-1,1]:
    x=side*173
    tube=box(x,174,-30,40,40,212).cut(box(x,174,-31,34,34,214))
    for z in [24,145]:
        tube=tube.cut(cyl(x-21,174,z,6.6,42,'X'))
        # Horizontal clamping sleeve inside upright; the vertical ties pass either side.
        spacer=cyl(x-17,174,z,10,34,'X').cut(cyl(x-18,174,z,6.6,36,'X'))
        add('Cross_sleeve_%d_%d'%(x,z),spacer,'alu')
        pin=cyl(142,174,z,6,60,'X').fuse(head(202,174,z,'X',12,5))
        add('Crossbolt_%d_%d'%(x,z),pin if side>0 else pin.mirror('YZ'),'bolt')
    add('Column_%d'%x,tube,'alu')
    for yy in [164,184]:
        plate=plate.cut(cyl(x,yy,-43,8.6,14))
        beam=beam.cut(cyl(x,yy,181,12.4,82))
        add('Beam_bush_%d_%d'%(x,yy),sleeve(x,yy,182,12,8.6,80),'metal')
        add('Tie_%d_%d'%(x,yy),cyl(x,yy,-42,8,304).fuse(head(x,yy,262,d=16,h=7)),'bolt')
    for xx,yy,l in anchors:
        x=side*xx
        plate=plate.cut(cyl(x,yy,-43,6.6,14))
        add('Foot_bush_%d_%d'%(x,yy),sleeve(x,yy,-30,10,6.6,l),'metal')
        add('Footbolt_%d_%d'%(x,yy),cyl(x,yy,-42,6,l+12).fuse(head(x,yy,l-30,d=13,h=5)),'bolt')
for x,yy in basefix:
    plate=plate.cut(cyl(x,yy,-43,6.6,14))
    add('Base_bush_%d_%d'%(x,yy),sleeve(x,yy,-30,10,6.6,46),'metal')
    add('Base_attach_%d_%d'%(x,yy),cyl(x,yy,-42,6,58).fuse(cyl(x,yy,16,16,1.5),head(x,yy,17.5,d=11,h=5)),'bolt')
plate=plate.cut(cyl(117,-100,-43,34,14))
add('Subplate',plate,'dark')
cq.exporters.export(plate,str(out/'Al_plate.step'))
cq.exporters.export(beam,str(out/'Al_beam.step'))
cq.exporters.export(parts['Column_173'],str(out/'Al_column.step'))
for fn in ['Al_plate','Al_beam','Al_column']:
    obj,=cq.importers.importStep(str(out/(fn+'.step'))).solids().vals()
    assert obj.isValid()
print('Al plate finished mass estimate, kg',round(plate.Volume()*2.7e-6,2))

add('Beam',beam,'metal')
for x in [-116,116]:
    for yy in [-119,174]:
        add('Foot_%d_%d'%(x,yy),cyl(x if yy>0 else x*.73,yy,-54,28,12),'shadow')
add('Ring',cyl(117,-100,16,39,4),'yellow')
add('Stem',cyl(117,-100,20,19,12),'shadow')
add('Button',rounded(cyl(117,-100,32,36,14),3),'red')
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
tests=0;candidates=0
for k,g in groups.items():
    if g not in ('Y','XZ'):continue
    dx,dy=(90,0) if g=='XZ' else (0,90)
    dz=20 if k in ['Z_slide','Frontplate','Clamp_assumed','D52_assumed','Neck_limit','Fan_limit','ER11_limit','Cutter'] else 0
    for obj in parts[k].Solids():
        b=obj.BoundingBox()
        hull=box((b.xmax+b.xmin)/2,(b.ymax+b.ymin)/2,b.zmin-dz,b.xlen+2*dx,b.ylen+2*dy,b.zlen+2*dz)
        for key,grp in groups.items():
            if grp!='body':continue
            candidates+=1
            if overlap(hull.BoundingBox(),bounds[key])<.0001:continue
            tests+=1
            common=hull.intersect(parts[key]).Volume()
            if common>.0001:print('SWEEP FAILURE',k,key,common)
            assert common<.0001
print('Sweeps Y +/-90, X +/-90, Z +/-20 vs frame: OK, envelope pairs',candidates,'requiring exact tests',tests)
print('Not a cutter/stock, wiring, limit switches, spindle or toolpath test.')
fn=out/'PCB160_Split_layout.step'
asm.export(str(fn))
re=cq.importers.importStep(str(fn)).solids().vals()
assert all(b.isValid() for b in re) and len(re)==sum(len(o.Solids()) for o in parts.values())
print('Assembly STEP valid solids',len(re))
chassis=cq.Assembly(name='PCB160_R01_Split')
for k,m,g,*_ in mesh:
    if g=='body':chassis.add(parts[k],name=k,color=cq.Color(color[m]))
fn=out/'PCB160_Split_frame.step'
chassis.export(str(fn))
re=cq.importers.importStep(str(fn)).solids().vals()
assert all(b.isValid() for b in re) and len(re)==sum(len(o.Solids()) for k,o in parts.items() if groups[k]=='body')
print('Frame STEP valid solids',len(re))
