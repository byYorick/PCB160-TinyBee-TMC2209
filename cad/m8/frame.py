"""PCB160 R01 M8. Parametric fit study in mm. Run from repository root."""
import os, runpy, sys, json, math, csv, tempfile
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
import cadquery as cq

here=Path(__file__).resolve().parent
root=here.parents[1]
out=Path(os.environ.get('FRAME_OUT',here/'out'))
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
asm=cq.Assembly(name='PCB160_M8')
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

# The lower assembly has exactly three structural prints and no common metal plate.
# R01 origin in XY at spindle. Lower and upper faces of the base are -30/+16.
ties=(-62,92)
screws=(-38,65,120)
railY=(-122,-39,39,122)
def bore(start,end,yy,zz,d):
    # Teardrop relief for the ceiling of a horizontal printed bore.
    r=d/2; a=r/math.sqrt(2)
    roof=prism('X',start,[(yy-a,zz+a),(yy+a,zz+a),(yy,zz+2*a)],end-start)
    return cyl(start,yy,zz,d,end-start,'X').fuse(roof).clean()
def key(yy,slot):
    # Key and open notch with radiused corners in plan. Nominal edge gap 0.30.
    g=.30 if slot else 0
    return prism('Z',-31 if slot else -30,
                 [(134-g,yy-11-g),(145,yy-11-g),(145,yy+11+g),(134-g,yy+11+g)],
                 48 if slot else 46,2+g)
def xpair(s):return [s,s.mirror('YZ')]
base=box(0,0,-30,280,280,46)  # square mating corners; outer radii on the side shoes
cuts=[]
for s in [-1,1]:
    # The M8 channels are wholly inside two uninterrupted transverse webs.
    for lo,hi in [(-116,-74),(-50,3),(12,80)]:
        cuts.extend([window('Z',-30,[(s*5,lo),(s*56,lo),(s*56,hi-12)],46,2.4),
                     window('Z',-30,[(s*5,lo+12),(s*5,hi),(s*56,hi)],46,2.4)])
    # Leave uninterrupted pads behind the three cross dowels and M8 seating faces.
    for lo,hi in ([(-117,-75),(-25,51),(104,130)] if s<0 else [(-25,51),(104,130)]):
        end=103 if lo==104 else 126
        if lo==104:
            cuts.append(window('Z',-30,[(s*86,lo),(s*end,lo),(s*end,hi),(s*86,hi)],46,3))
        else:
            cuts.extend([window('Z',-30,[(s*86,lo),(s*end,lo),(s*end,hi-12)],46,2.5),
                         window('Z',-30,[(s*86,lo+12),(s*86,hi),(s*end,hi)],46,2.5)])
    for yy in railY:cuts.append(cyl(s*72,yy,-31,5.6,48))
    for xx,yy in [(18,-128),(26,115)]:cuts.append(cyl(s*xx,yy,-31,5.6,48))
    for yy in [-25,13]:
        cuts.append(window('X',-141 if s<0 else 125,[(yy,-23),(yy+32,-23),(yy+16,4)],16,2))
    for a,b in [(24,60),(86,124)]:
        cuts.append(window('Y',-141,[(s*a,-23),(s*b,-23),(s*(a+b)/2,7)],26,2))
cuts.append(window('Y',-141,[(-11,-23),(11,-23),(0,5)],26,2))
cuts.extend([cyl(117,-100,-31,22.5,48),cyl(117,-100,-31,34,42)])
for yy in ties:
    cuts.extend(xpair(key(yy,True)))
    cuts.append(bore(-141,141,yy,-10,9.6))
for yy in screws:
    cuts.extend(xpair(bore(110,141,yy,3,7)))
    cuts.extend(xpair(cyl(120,yy,-7,10.6,24)))
base=base.cut(*cuts).clean()
printable('01_Base',base,[280,280,46])

# Common front/rear planes at Y=±140 and a continuous 46 mm fascia.
# Keep the radius only at the exposed front corner of each shoe.
shoe=box(171,0,-30,62,280,46)
shoe=shoe.fillet(6,[e for e in shoe.Edges() if e.Center().x>201 and e.Center().y<0 and e.Length()==46])
back=prism('X',148,[(-78,15),(140,15),(140,182),(77,182),(63,168)],54)
right=shoe.fuse(back,*[key(yy,False) for yy in ties]).clean()
# Continue the triangular front truss, leaving a web before the forward foot.
right=right.cut(window('Y',-140,[(152,-23),(190,-23),(171,7)],19,2))
for pts in [[(-24,-15),(16,-15),(-4,8)],[(23,-15),(52,-15),(40,12)],
            [(20,20),(82,20),(82,85)],[(-23,46),(11,20),(11,82)],
            [(24,41),(24,82),(80,140),(80,100)]]:
    right=right.cut(window('X',139,pts,64,2.3))
for a,b in [(-63,-5),(13,69)]:
    right=right.cut(prism('Z',19,[(162,a),(188,a),(188,b),(162,b)],180,4))
# Rear face of the cap is coplanar with the rear of the shoe.
end=prism('X',194.4,[(88,147),(140,147),(140,252),(128,265),(98,265),(88,255)],7.6,3)
lip=prism('X',178,[(88,145),(97.6,145),(97.6,263),(88,255)],24,2)
right=right.fuse(end,lip).clean()
right=right.cut(window('X',194.4,[(97,193),(133,193),(125,244)],7.6,3))
for yy in ties:right=right.cut(bore(133,203,yy,-10,9.6))
for yy in screws:right=right.cut(bore(139,203,yy,3,7))
for xx in [162,183]:
    # Rear insertion of 10x10x5 square nut, thread axis Z. M6 screw from inside beam.
    right=right.cut(box(xx,129,158.7,10.6,32.2,5.3),cyl(xx,118,152,6.8,31))
# Feet attach to the underside only. M6 insert pockets subject to the actual insert OD.
for yy in [-108,115]:right=right.cut(cyl(174,yy,-31,8.4,15))
right=right.clean()
if os.getenv('R01_POST'):
    right,=cq.importers.importStep(os.environ['R01_POST']).solids().vals()
    print('Custom R01 post, assembly coordinates:',os.environ['R01_POST'])
left=right.mirror('YZ')
for obj in (base,left,right):
    bb=obj.copy(mesh=False).BoundingBox()
    print(bb.ymin,bb.ymax,bb.zmin)
    assert np.allclose([bb.ymin,bb.ymax,bb.zmin],[-140,140,-30],atol=.001)
for yy in (-139.99,139.99):
    for side in (-1,1):
        for x in (139.98,140.02):
            assert any(o.isInside(V(side*x,yy,0)) for o in (base,left,right))
print('All 3 parts flush: front -140, rear +140, bottom -30. Seam checks OK.')
printable('02_Left',left,[68,280,295])
printable('03_Right',right,[68,280,295])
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


# All lower support parts are PETG and standard fasteners. No slab, inner tubes or steel liner.
def tube(x,yy,z,d,inner,length,axis='X'):
    return cyl(x,yy,z,d,length,axis).cut(cyl(x,yy,z,inner,length,axis))
def hexnut(x,yy,z,af,bore_d,h,axis='X'):
    pl=cq.Plane(origin=(x,yy,z),normal=(1,0,0) if axis=='X' else (0,0,1))
    return cq.Workplane(pl).polygon(6,2*af/math.sqrt(3)).extrude(h).val().cut(cyl(x,yy,z,bore_d,h,axis))
def sides(label,shape,col):
    for tag,obj in zip(['R','L'],xpair(shape)):add(label+'_'+tag,obj,col)
color.update(tie='#d19a3a',washer='#aeb8bf',fast='#6f8092')
for yy in ties:
    add(f'Rod_M8_{yy}',cyl(-215,yy,-10,8,430,'X'),'tie')
    sides(f'Washer_M8_{yy}',tube(202,yy,-10,24,8.4,2),'washer')
    sides(f'Lock_M8_{yy}',hexnut(204,yy,-10,13,8,8),'fast')
for yy in screws:
    sides(f'Washer_M6_{yy}',tube(202,yy,3,18,6.4,1.6),'washer')
    sides(f'Bolt_M6x90_{yy}',cyl(113.6,yy,3,6,90,'X').fuse(head(203.6,yy,3,'X',10,6)),'bolt')
    sides(f'Barrel_M6_{yy}',cyl(120,yy,-7,10,20).cut(cyl(114,yy,3,6,12,'X')),'fast')
# Standard through-bolts into T-slots. Front bolt pair also captures hollow feet.
for x in [-72,72]:
    for yy in railY:
        add('Rail_washer_%d_%d'%(x,yy),sleeve(x,yy,-31.5,15,5.4,1.5),'washer')
        add('Rail_bolt_%d_%d'%(x,yy),cyl(x,yy,-31.5,5,55).fuse(cyl(x,yy,-36.5,9,5)),'bolt')
    # Front hollow stabiliser pad around mounting screw. Bonded ring, no extra holes.
    add('Front_foot_%d'%x,sleeve(x,-122,-52,30,18,22),'shadow')
for x,yy in [(-18,-128),(18,-128),(-26,115),(26,115)]:
    add('Drive_washer_%d_%d'%(x,yy),sleeve(x,yy,-31,13,5.4,1),'washer')
    add('Drive_nut_%d_%d'%(x,yy),hexnut(x,yy,-35,8,5,4,'Z'),'fast')
    add('Drive_bolt_%d_%d'%(x,yy),cyl(x,yy,-37,5,60).fuse(head(x,yy,23,d=9,h=5)),'bolt')
# The R01 aluminium beam remains external. Nothing metal inside the printed columns except fixings.
beam=box(0,118,182,388,40,80).cut(box(0,118,185,390,34,74))
for x in [-183,-162,162,183]:
    beam=beam.cut(cyl(x,118,181,6.8,5),cyl(x,118,258,18,5))
    add('X_nut_%d'%x,box(x,118,159,10,10,5).cut(cyl(x,118,158,6,7)),'fast')
    add('X_washer_%d'%x,sleeve(x,118,185,14,6.4,1.6),'washer')
    add('X_bolt_%d'%x,cyl(x,118,156.6,6,30).fuse(head(x,118,186.6,d=10,h=6)),'bolt')
add('Beam',beam,'metal')
cq.exporters.export(beam,str(out/'Beam_388.step'))
for yy in [-108,115]:
    sides('Insert_%d'%yy,sleeve(174,yy,-30,8,6,12),'fast')
    sides('Foot_%d'%yy,cyl(174,yy,-52,32,17).fuse(cyl(174,yy,-35,6,16)),'shadow')
    sides('Adjust_%d'%yy,hexnut(174,yy,-35,10,6,5,'Z'),'washer')
add('Ring',cyl(117,-100,16,39,4),'yellow')
add('Stem',cyl(117,-100,20,19,12),'shadow')
add('Button',rounded(cyl(117,-100,32,36,14),3),'red')
# Reuse R01 envelopes, independent of R02.
import contextlib,io
with contextlib.redirect_stdout(io.StringIO()):
    r=runpy.run_path(str(root/'cad/layout.py'), init_globals={'EXPORT_LAYOUT':False})
for k,(s,_) in r['pieces'].items():
    if k.startswith(('Support_','Beam_','Post_')):continue
    # New compact Z concept keeps the spindle on the Y origin with X 56 mm forward.
    if k.startswith(('X_guide','X_block')):s=s.translate((0,-56,0))
    if k=='Backplate':s=box(0,80,120,110,10,204)
    if k=='Z_fixed':s=box(0,59,120,100,32,204)
    if k=='Z_drive_upper_limit':s=box(0,59,324,44,44,76)
    if k=='Z_lower_end':s=box(0,59,108.5,20,20,11.5)
    if k=='Z_slide':s=box(0,40,182,100,6,80)
    if k=='Frontplate':s=box(0,34,182,100,6,80)
    if k=='Clamp_assumed':s=box(0,-2,207,90,66,30).cut(cyl(0,0,206,52,32))
    stat=k.startswith('X_guide')
    mat=('rail' if stat else 'metal' if k in ['Backplate','D52_assumed','Clamp_assumed','Z_slide','Frontplate','Neck_limit'] else
         'bright' if k.startswith('X_block') else 'dark' if k in ['Fan_limit','Z_drive_upper_limit','ER11_limit'] else 'alu')
    add(k,s,mat,'Xfixed' if stat else 'XZ')
print('R01 flush: X centre at Y=118, compact Z envelope, spindle axis Y=0')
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
fn=out/'PCB160_M8_layout.step'
asm.export(str(fn))
re=cq.importers.importStep(str(fn)).solids().vals()
assert all(b.isValid() for b in re) and len(re)==sum(len(o.Solids()) for o in parts.values())
print('Assembly STEP valid solids',len(re))
chassis=cq.Assembly(name='PCB160_R01_M8')
for k,m,g,*_ in mesh:
    if g=='body':chassis.add(parts[k],name=k,color=cq.Color(color[m]))
fn=out/'PCB160_M8_frame.step'
chassis.export(str(fn))
re=cq.importers.importStep(str(fn)).solids().vals()
assert all(b.isValid() for b in re) and len(re)==sum(len(o.Solids()) for k,o in parts.items() if groups[k]=='body')
print('Frame STEP valid solids',len(re))
