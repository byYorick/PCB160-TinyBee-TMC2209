"""Re-import STEP and check exact interference for overlapping bounds; write installed Z."""
from axis import b,O,D,write_step,cyl
import csv, gzip, itertools, json
from copy import copy
from collections import Counter
import numpy as np
rows=list(csv.DictReader((O/'parts.csv').open(encoding='utf-8-sig'),delimiter=';'))
moving={r['name'] for r in rows if int(r['moving'])}
zasm=b.import_step(O/'R01_Z40.step')
Z={o.label:o for o in zasm.children}
assert list(Z)==[r['name'] for r in rows] and zasm.is_valid
print('Z: STEP readback',len(Z), 'bodies, moving',len(moving))
for r in rows:
    if int(r['custom']):
        obj=b.import_step(O/'parts'/(r['name']+'.step'))
        assert obj.is_valid and len(obj.solids())==1 and abs(obj.volume/1000-float(r['cm3']))<.001
print('All individual STEPs match nominal geometry')
def box(obj):
    bb=obj.bounding_box()
    return np.array([list(bb.min),list(bb.max)])
def overlap(a,c):
    return bool(np.all(np.minimum(a[1],c[1])-np.maximum(a[0],c[0])>1e-4))
def common(a,c):
    o=a&c
    return sum(s.volume for s in o.solids()) if o is not None else 0
fail=[]
def test(a,obj,c,other,label):
    v=common(obj,other)
    if v>1e-4:
        print('INTERFERENCE',label,a,c,v,flush=True)
        fail.append((a,c,label))
def compare(A,B,label,same=False):
    BB={n:box(o) for n,o in B.items()}
    cnt=0
    for a,obj in A.items():
        ba=box(obj)
        for c,other in B.items():
            if same and c<=a:continue
            if overlap(ba,BB[c]):
                cnt+=1
                test(a,obj,c,other,label)
    print(label,'exact tests',cnt,flush=True)
fixed={n:o for n,o in Z.items() if n not in moving}
travel={n:o for n,o in Z.items() if n in moving}
compare(fixed,fixed,'fixed',True)
compare(travel,travel,'travelling',True)
for q in (-24,-20,-13.4,0,20,24):
    compare({n:b.Pos(0,0,q)*o for n,o in travel.items()},fixed,'q='+str(q))
old=b.import_step(O/'2040'/'Context.step')
groups={name.replace('.', '_'):g for name,m,g,v,f in json.loads(gzip.decompress((O/'2040'/'scene.json.gz').read_bytes()))[1]}
world={}; trucks={}
for part in list(old.children):
    n=part.label
    if n.startswith('X_block_'):
        x,h=map(float,n.split('_')[-2:])
        p=part.solids()[0]
        for dx in (-10,10):
            for dz in (-10,10):
                p=p-cyl('y',x+dx,86.75,h+dz,3,3.5)
        p.label=n;p.color='#087676'
        trucks[n]=p
    elif groups[n]!='XZ':world[n]=part
assert len(trucks)==4 and 'Z_fixed' not in world
assert len(world)+len(trucks)==sum(g!='XZ' or n.startswith('X_block') for n,g in groups.items())
assert sum(n.startswith('X_2040_') for n in world)==2
assert sum(n.startswith('Profile_') for n in world)==2
compare(Z,trucks,'X interface')
# Swept boxes for X and Z against the static frame. Y stage also swept +/-90.
count=0
BB={n:box(o) for n,o in world.items()}
for n,obj in Z.items():
    lim=box(obj)
    e=np.array([90.,0.,20. if n in moving else 0.])
    hull=lim+np.array([-e,e])
    for key,other in world.items():
        wb=BB[key]
        if groups[key]=='Y':
            wb=wb+np.array([[0,-90,0],[0,90,0]])
        if not overlap(hull,wb): continue
        if n=='XN' and key=='X_Tr8':
            for x in [-90,-80,0,80,90]:test(n,b.Pos(x,0,0)*obj,key,other,'thread fit')
            continue
        if n=='tool' and groups[key]=='Y':
            if key in ('FR4_blank','POM_spoilboard'):
                print('Intended/conditional tool envelope',key,'CAM must limit depth')
                continue
            # Evaluate individual pins and bolt heads, not a single box around the pair.
            for solid in other.solids():
                sb=box(solid)+np.array([[0,-90,0],[0,90,0]])
                if not overlap(hull,sb):continue
                print('Excluded at full travel with lowered tool:',key,'X range',sb[:,0].round(3))
                field=hull+np.array([[10,0,0],[-10,0,0]])
                assert not overlap(field,sb),key
                assert sb[1,2]+3 < 96.0
            continue
        count+=1
        if groups[key]=='Y':
            fail.append((n,key,'Y swept box'))
            print('Y envelope overlap',n,key)
        else:
            tool=b.Pos(*hull.mean(axis=0))*b.Box(*(hull[1]-hull[0]))
            test(n,tool,key,other,'XYZ sweep')
for stick in (12,16,22):
    contact=92.6+stick-122
    assert -20<contact<20 and contact-1.8>=-20
    print('Tool projection, q contact, q at 1.8mm, minimum tip at q=-20:',stick,round(contact,2),round(contact-1.8,2),102-stick)
    assert 122+contact-1.8-stick > 81
print('Frame swept tests',count,'failures',fail)
assert not fail
allparts=list(world.values())+list(trucks.values())+list(Z.values())
for p in allparts:p.parent=None
for n in set(Z)&set(world):world[n].label='Y_'+n
new=b.Compound(children=allparts,label='PCB160_R01_Open_Z40')
write_step(new,O/'PCB160_R01_Z40.step')
back=b.import_step(O/'PCB160_R01_Z40.step')
assert len(back.solids())==len(new.solids()) and back.is_valid
assert len(set(o.label for o in back.children))==len(allparts)
print('Full machine STEP readback OK',len(back.solids()),'solids')
