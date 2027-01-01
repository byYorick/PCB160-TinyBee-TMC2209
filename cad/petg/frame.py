"""PCB160 R01-P. Parametric fit study in mm. Run from repository root."""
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
asm=cq.Assembly(name='PCB160_R01P')
color={'petg':'#096764','bright':'#0c807b','metal':'#c9d0d6','alu':'#9baaba','bolt':'#d1d8dd','dark':'#27303a','shadow':'#121820','red':'#df382a','yellow':'#ffbd13','stock':'#c67c52'}
parts={};mesh=[];printed=[];raw={};groups={}
def add(name,s,m,g='body'):
    assert name not in parts and s.isValid() and s.Volume()>0, name
    parts[name]=s
    groups[name]=g
    asm.add(s,name=name,color=cq.Color(color[m]))
    vs,fs=s.tessellate(.08,.16)
    mesh.append([name,m,g,[p.toTuple() for p in vs],fs])
def printpart(name,s,side='Z',qty=1,material='petg',group='body'):
    # Flat face on bed. Identical copies do not require separate files.
    assert len(s.Solids())==1 and s.isValid(),name
    if qty==2:
        add(name+'_R',s,material,group)
        add(name+'_L',s.mirror('YZ'),material,group)
    else:add(name,s,material,group)
    if side=='X':s=s.rotate((0,0,0),(0,1,0),-90)
    if side=='-X':s=s.rotate((0,0,0),(0,1,0),90)
    if side=='Y':s=s.rotate((0,0,0),(1,0,0),90)
    if side=='-Z':s=s.rotate((0,0,0),(1,0,0),180)
    b=s.BoundingBox()
    s=s.translate((-b.xmin,-b.ymin,-b.zmin))
    path=stl/(name+'.stl')
    s.exportStl(str(path),tolerance=.03,angularTolerance=.12)
    a=np.fromfile(path,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
    edges=Counter((tuple(t[i]),tuple(t[(i+1)%3])) for t in a for i in range(3))
    assert all(n==1 and edges[(v,u)]==1 for (u,v),n in edges.items()),name
    assert np.linalg.det(a).sum()>0
    assert max(b.xlen,b.ylen)<290 and b.zlen<245
    printed.append([name,qty,*(round(j,2) for j in (b.xlen,b.ylen,b.zlen,s.Volume()/1000,s.Area()/100))])
    raw[name]=s
    print('STL',printed[-1],flush=True)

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

# Four 40 x 40 x 3 box sections on edge. Vertical bolts enter through lower service holes.
for j,cy in enumerate((-122,0,122,174)):
    tube=box(0,cy,-40,380,40,40).cut(box(0,cy,-37,382,34,34))
    holes=[]
    if j<3:holes += [(x,cy,5.6) for x in (-72,72)]
    if j==0:holes += [(x,-128,5.6) for x in (-18,18)]
    if j==2:holes += [(x,115,5.6) for x in (-26,26)]
    if j<=1:holes += [(x,cy,6.6) for x in (-169,-122,122,169)]
    if j==2:holes += [(x,cy,6.6) for x in (-169,169)]
    if j==3:holes += [(x,cy,8.6) for x in (-169,169)]
    for x,yy,d in holes:
        tube=tube.cut(cyl(x,yy,-4,d,5),cyl(x,yy,-41,18 if d>6 else 16,6))
    add('Tube_'+str(j),tube,'alu')
# The two end saddles are lighter than the R01 280 mm sheet. Metal collars set Y rail height.
for sign in [-1,1]:
    cy=sign*122
    seat=prism('Z',0,[(-87,cy-18),(87,cy-18),(87,cy+18),(-87,cy+18)],16,4)
    for x in [-72,72]:seat=seat.cut(cyl(x,cy,-1,16.6,18))
    for x in [-1,1]:
        seat=seat.cut(cyl(x*(18 if sign<0 else 26),-128 if sign<0 else 115,-1,5.6,18))
        seat=seat.cut(window('Z',0,[(x*38,cy-11),(x*59,cy-11),(x*59,cy+11),(x*38,cy+11)],16,3))
    printpart('01_Front' if sign<0 else '02_Back',seat)
for x in [-72,72]:
    for cy in [-122,0,122]:
        add('Y_spacer_%d_%d'%(x,cy),sleeve(x,cy,0,16,5.6,16),'metal')
        add('Y_screw_%d_%d'%(x,cy),cyl(x,cy,-3,5,25).fuse(cyl(x,cy,-8,9,5)),'bolt')
for x,yy in [(-26,115),(26,115),(-18,-128),(18,-128)]:
    add('M5mount_%d_%d'%(x,yy),cyl(x,yy,-12,5,35).fuse(head(x,yy,23,d=9,h=5)),'bolt','Yfixed')
# X direction tie bars are offset from all vertical bolts. Ends clamp PETG to tube ends.
for yy in [-110,-10,10,134,162]:
    add('Rod_'+str(yy),cyl(-206,yy,-21,6,412,'X'),'bolt')
    for k,s in enumerate(pair(cyl(206,yy,-21,19,2,'X').fuse(head(208,yy,-21,'X',12,5)))):
        add('End_%d_%d'%(yy,k),s,'bolt')
# Side truss sections with alternating diagonals. Flat faces, same STL both sides.
def truss(axis,start,low,high,z0,z1,left,right,pitch,t):
    s=prism(axis,start,[(low,z0),(high,z0),(high,z1-6),(high-6,z1),(low+6,z1),(low,z1-6)],t,2)
    x=left;i=0
    while x+pitch<=right+.01:
        za,zb=(z0+8,z1-8) if i%2==0 else (z1-8,z0+8)
        s=s.cut(window(axis,start,[(x,za),(x+pitch,za),(x+pitch/2,zb)],t,2))
        x+=pitch*.5+8.6;i+=1
    return s
for name,lo,hi,left,right,holes in [('03_SideF',-194,-.25,-146,-21,[-161,-110,-10]),('04_SideR',.25,194,21,123,[10,134,162])]:
    # leave a continuous pad at each tie rod
    s=truss('X',190,lo,hi,-40,12,left,right,43,16)
    if name.endswith('R'):
        s=s.cut(window('X',190,[(143,4),(183,4),(182,-31)],16,3))
    else:
        s=s.cut(window('X',190,[(-185,4),(-160,4),(-185,-31)],16,2))
    for yy in holes:
        s=s.fuse(cyl(190,yy,-21,19,16,'X')).clean().cut(cyl(189,yy,-21,6.6,18,'X'))
    printpart(name,s,'X',2)
# Front fascia. Fastens into corner pods.
face=truss('Y',-194,-140,140,-40,12,-116,116,42,16)
for x in [-128,128]:
    for z in [-26,-2]:
        face=face.cut(cyl(x,-195,z,5.6,18,'Y'))
        add('Facebolt_%d_%d'%(x,z),head(x,-194,z,'Y',10,4).mirror('XZ',(0,-194,0)),'bolt')
printpart('05_Nose',face,'Y')
# Two hollow corner pieces. Upper flange bridges onto the front tube.
for sign in [-1,1]:
    pod=box(154,-160,-40,72,36,52).fuse(box(165,-186,-40,50,16,52),box(169,-122,0,42,40,12)).clean()
    # Accessible from below, uninterrupted lid for a 22 mm panel operator.
    pod=pod.cut(box(160,-161,-41,48,28,47),box(165,-181,-41,38,15,47)).clean()
    for z in [-26,-2]:pod=pod.cut(cyl(128,-179,z,5.6,38,'Y'))
    pod=pod.cut(cyl(183,-161,-21,6.6,8,'X'),cyl(169,-122,-1,10.5,15))
    if sign>0:pod=pod.cut(cyl(164,-168,4,22.5,10))
    else:pod=pod.mirror('YZ')
    printpart('06_Stop' if sign>0 else '07_Corner',pod,'-Z')
    add('SideCap'+str(sign),pair(head(206,-161,-21,'X'))[int(sign<0)],'bolt')
    add('Pod_bush'+str(sign),sleeve(sign*169,-122,0,10,6.6,12),'metal')
    add('Pod_cap'+str(sign),head(sign*169,-122,12),'bolt')
# Recess-free E-stop mockup. No electrical parts in this study.
add('Stop_ring',cyl(164,-168,12,46,4),'yellow')
add('Stop_stem',cyl(164,-168,16,23,13),'shadow')
add('Stop',rounded(cyl(164,-168,29,38,15),3),'red')
# Horizontal webs tie the central and front crosspieces next to the tool envelope.
wing=prism('Z',0,[(95,-142),(143,-142),(143,18),(95,18)],14,5)
for yy in [-122,0]:
    wing=wing.cut(cyl(122,yy,-1,10.5,16))
    for x in [-122,122]:
        add('Wing_cap_%d_%d'%(x,yy),head(x,yy,14),'bolt')
        add('Wing_bush_%d_%d'%(x,yy),sleeve(x,yy,0,10,6.6,14),'metal')
for i in range(4):
    x1,x2=(102,136) if i%2 else (136,102)
    yy=-110+i*26
    wing=wing.cut(window('Z',0,[(x1,yy),(x1,yy+39),(x2,yy+19.5)],14,2.2))
printpart('08_Wing',wing,'Z',2)
# Tower. The identical outer faces go on the print bed. Two halves trap a 30 mm square column.
# Rib layout in the YZ plane. Through ties flank the centreline of the column.
outline=[(-17,0),(194,0),(194,171),(184,181.7),(133,181.7),(118,169),(21,19),(-17,19)]
web=prism('X',148,outline,42,3)
for pts in [[(35,12),(86,12),(67,60)],[(72,73),(95,17),(134,87)],
            [(79,99),(143,111),(143,170)],[(104,15),(143,15),(143,81)]]:
    web=web.cut(window('X',148,pts,42,3))
web=web.cut(box(169,174,-1,30.6,30.6,184),cyl(169,0,-1,10.5,22),cyl(169,122,-1,10.5,18))
ties=[(35,21),(144,97),(164.8,38),(164.8,145)]
for yy,zz in ties:
    web=web.cut(cyl(147,yy,zz,5.6,44,'X'))
# Keep skins and full-width nodes around bolts. The inner relief opens to both bed-parallel faces.
if os.getenv('FULL_WEB')!='1':
    pocket=prism('X',160,[(24,21),(109,21),(130,37),(130,174),(24,174)],18,5)
    for yy,zz in ties[:2]:pocket=pocket.cut(cyl(159,yy,zz,24,20,'X'))
    web=web.cut(pocket)
# Sockets for clamp bolts through the two skins and through the metal column.
half=web.intersect(box(158.5,90,-1,21,240,185))
# Opposite hand. Each STL is used twice on the diagonal across the two posts.
printpart('09_Tower',half,'X',2,'bright')
back=half.mirror('YZ',(169,0,0))
printpart('10_TowerMirror',back,'-X',2,'bright')
core=box(169,174,0,30,30,182).cut(box(169,174,-1,25,25,184))
for yy,zz in ties[2:]:core=core.cut(cyl(147,yy,zz,5.6,44,'X'))
for i,s in enumerate(pair(core)):add('Column_'+str(i),s,'alu')
for i in [-1,1]:
    add('Column_tie_'+str(i),cyl(i*169,174,-3,8,272),'bolt')
    add('Column_head_'+str(i),head(i*169,174,269,d=16,h=7),'bolt')
    add('Mid_cap_'+str(i),head(i*169,122,15,d=13),'bolt')
    add('Mid_sleeve_'+str(i),sleeve(i*169,122,0,10,6.6,15),'metal')
    add('Foot_cap_'+str(i),head(i*169,0,19,d=14),'bolt')
    add('Foot_sleeve_'+str(i),sleeve(i*169,0,0,10,6.6,19),'metal')
for yy,zz in ties:
    for i,s in enumerate(pair(cyl(148,yy,zz,5,42,'X').fuse(head(190,yy,zz,'X',10,4)))):
        add('Tie_%d_%s'%(zz,i),s,'bolt')
# Closed rectangular aluminium crossbeam with vertical tie bushings.
beam=box(0,174,182,380,40,80).cut(box(0,174,185,382,34,74))
for x in [-169,169]:
    beam=beam.cut(cyl(x,174,181,12.3,82))
    add('Spindle_beam_bush_'+str(x),sleeve(x,174,182,12,8.6,80),'metal')
add('Crossbeam',beam,'metal')
# Paired beam end shoes, clipped around the ends. The column tie clamps through the metal sleeve.
cap=prism('X',190,[(146,182),(194,182),(194,257),(184,269),(155,269),(146,260)],9,3)
cap=cap.fuse(box(176.5,169,262,35,28,7),box(184.5,150,183,13,8,78)).clean()
cap=cap.cut(cyl(169,174,261,12.4,10))
cap=cap.cut(window('X',189,[(155,198),(185,198),(185,244)],11,3))
printpart('11_Cap',cap,'-X',1,'bright')
printpart('12_CapL',cap.mirror('YZ'),'X',1,'bright')
for x in [-169,169]:
    add('Cap_bush_'+str(x),sleeve(x,174,262,12,8.6,7),'metal')
# Front and rear feet are mock-ups for support locations.
for x in [-168,168]:
    for yy in [-139,137]:
        add('Rubber_%d_%d'%(x,yy),cyl(x,yy,-52,32,12),'shadow')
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
with (out/'print.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['STL','шт','X мм','Y мм','Z мм','объем 1 шт см3','площадь 1 шт см2'])
    w.writerows(printed)
print('R01-P only. Volume cm3',sum(a[1]*a[5] for a in printed))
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
# Conservative swept Y volume vs every added chassis body. No moving contacts ignored in the new frame.
def swept(s,axis,d):
    b=s.BoundingBox()
    setattr(b,axis+'min',getattr(b,axis+'min')-d)
    setattr(b,axis+'max',getattr(b,axis+'max')+d)
    return b
for k,g in groups.items():
    if g!='Y': continue
    for t,h in groups.items():
        if h=='body':assert overlap(swept(parts[k],'y',90),bounds[t])<1e-4,(k,t)
# Continuous X and Z envelopes of moving head vs new side parts and beam.
for k,g in groups.items():
    if g!='XZ':continue
    b=swept(parts[k],'x',90)
    if k in ['Z_slide','Frontplate','Clamp_assumed','D52_assumed','Neck_limit','Fan_limit','ER11_limit','Cutter']:
        b.zmin-=20;b.zmax+=20
    for t,h in groups.items():
        if h=='body':assert overlap(b,bounds[t])<1e-4,(k,t)
print('Continuous Y +/-90 and X/Z +/-90/20 versus new frame: OK. Cutter/stock not part of this check.')
filename=out/'PCB160_R01P.step'
asm.export(str(filename))
bodies=cq.importers.importStep(str(filename)).solids().vals()
assert len(bodies)==sum(len(s.Solids()) for s in parts.values()) and all(s.isValid() for s in bodies)
print('Imported STEP solids',len(bodies))
frame=cq.Assembly(name='R01P_FRAME')
for name,s in parts.items():
    if groups[name]=='body':
        frame.add(s,name=name,color=cq.Color(color[next(it[1] for it in mesh if it[0]==name)]))
fn=out/'R01P_frame.step'
frame.export(str(fn))
reimport=cq.importers.importStep(str(fn)).solids().vals()
assert len(reimport)==sum(len(parts[k].Solids()) for k in parts if groups[k]=='body') and all(o.isValid() for o in reimport)
print('Frame STEP solids',len(reimport))
