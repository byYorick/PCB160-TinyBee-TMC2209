"""Straight hex-key shaft clearance for four 2040 profiles and their mounting hardware.
Only the parts already installed at each listed stage are considered.
"""
from axis import b,O,cyl
import numpy as np
from math import sqrt
import gzip,json
S=json.loads(gzip.decompress((O/'2040'/'scene.json.gz').read_bytes()))[1]
g={n.replace('.','_'):grp for n,m,grp,v,f in S}
old=b.import_step(O/'2040'/'Context.step')
A={p.label:p for p in old.children}
def box(o):
    bb=o.bounding_box()
    return np.array([list(bb.min),list(bb.max)])
BB={n:box(o) for n,o in A.items()}
def overlap(a,c):return np.all(np.minimum(a[1],c[1])-np.maximum(a[0],c[0])>1e-4)
def vol(a,c):
    part=a&c
    return sum(s.volume for s in part.solids()) if part is not None else 0
checks=0;bad=[]
def check(key,axis,sign,sw,stage):
    global checks
    B=BB[key];xyz=B.mean(axis=0);i='xyz'.index(axis)
    xyz[i]=B[int(sign>0),i]+sign*60
    tool=cyl(axis,*xyz,sw*2/sqrt(3)+.3,120)
    bb=box(tool);checks+=1
    for n,c in A.items():
        if n==key or not overlap(bb,BB[n]) or not stage(n):continue
        if vol(c,tool)>1e-4:bad.append((key,n))
pre=lambda n:g[n] not in ('Y','XZ')
for n in A:
    if n.startswith('X_FootM5_'):check(n,'z',-1,4,lambda k:k.startswith(('X_Foot','X_Cheek')))
    if n.startswith('X_bolt_'):check(n,'z',1,5,lambda k:pre(k) and (not k.startswith('X_') or k.startswith(('X_Foot','X_Cheek','X_bolt_','X_nut_'))))
    if n.startswith('X_EndM5_'):check(n,'y',1,4,lambda k:pre(k) and not k.startswith(('X_Ext','X_Shim')))
    if n.startswith('X_HousingBolt_'):check(n,'y',1,2.5,lambda k:pre(k) and not k.startswith(('X_Ext','X_Shim')))
    if n.startswith('X_ExtBolt_'):check(n,'y',1,4,pre)
    if n.startswith('X_ElbowBolt_'):check(n,'y',1,3,pre)
    if n.startswith('X_MotorBolt_'):check(n,'x',-1,2.5,lambda k:k.startswith(('X_Motor','X_Flange','X_NEMA','X_Pilot')))
    if n.startswith('X_CoverBolt_'):
        side=n.split('_')[2]
        check(n,'x',int(side),2.5,lambda k:k.startswith(('X_Lid_'+side,'X_Housing_'+side,'X_Tr8')))
    if n.startswith('X_PlateBolt_'):check(n,'y',-1,2.5,lambda k:k.startswith(('X_Strip','X_2040')))
    if n.startswith('Y_TopBolt_'):check(n,'z',1,2.5,lambda k:k.startswith(('Y_Top','Profile_')))
    if n.startswith('Y_PadBolt_'):check(n,'z',-1,4,lambda k:k.startswith(('Y_Riser','Profile_')))
    if n.startswith('X_LowM5_'):check(n,'y',1,3,pre)
    if n.startswith('X_M3_'):check(n,'y',-1,2.5,pre)
    if n.startswith('YD_Anchor_'):check(n,'z',1,4,lambda k:pre(k) and not k.startswith('X_'))
    if n.startswith('YD_NutBolt_'):check(n,'z',1,3,lambda k:k in ('Table_215x210','YD_Nut'))
    if n.startswith('YD_MotorBolt_'):check(n,'y',-1,2.5,lambda k:k.startswith(('YD_Flange','YD_Motor','YD_Pilot','YD_Shaft')))
    if n.startswith('YD_LinkBolt_'):check(n,'y',1,4,pre)
    if n.startswith('YD_CapBolt_'):
        check(n,'y',1 if 'Rear' in n else -1,2.5,lambda k:k.startswith(('YD_Front','YD_Rear','YD_Anchor','YD_Tr8','YD_Inner','YD_Outer','YD_Lock')))
    if n.startswith('Rail_bolt_'):check(n,'z',-1,4,pre)
    if n.startswith('Y_M3_'):check(n,'z',1,2.5,lambda k:pre(k) and not k.startswith('X_'))
print('Straight 120 mm hex shaft, across corners plus 0.3 mm on diameter:',checks,'positions. Conflicts:',bad,flush=True)
assert checks==223 and not bad
tested=0;shaft_checks=0
for n,c in A.items():
    if g[n]!='Y':continue
    for obj in c.solids():
        a=box(obj)+np.array([[0,-90,0],[0,90,0]])
        for key in A:
            if g[key]=='Y':continue
            if key=='YD_Tr8' and n=='YD_Nut':
                for shift in (-90,-80,0,80,90):
                    moved=b.Pos(0,shift,0)*obj
                    assert vol(moved,A[key])<.0001 and abs(moved.distance_to(A[key])-.025)<.0001
                    shaft_checks+=1
                continue
            if key.startswith(('YD_','Drive_','Y_Riser_','Y_Top','Y_FootNut_','Profile_','Y_PadBolt_','Rail_bolt_','X_2040_','X_Web','X_Cheek','X_Foot')) and overlap(a,BB[key]):
                sweep=b.Pos(*a.mean(axis=0))*b.Box(*(a[1]-a[0]))
                assert vol(sweep,A[key])<.0001,(n,key)
            tested+=1
print('Swept Y moving solids at +/-90 versus new profile supports, no collisions; total bounding-box candidates',tested)

assert shaft_checks==5
assert np.isclose(BB['Table_215x210'][0,2],69)
for key in ('YD_Front','YD_Rear','YD_Flange','YD_Motor','YD_Coupler'):
    print(key,'minimum vertical clearance to table underside mm',round(69-BB[key][1,2],3))
for dy,key in ((90,'YD_Rear'),(-90,'YD_Front')):
    gap=(b.Pos(0,dy,0)*A['YD_Nut']).distance_to(A[key])
    print('Y',dy,'nut clearance mm',round(gap,3))
    assert gap>7.99
print('Thread envelope sampled at',shaft_checks,'positions. Check physical backlash on a prototype.')
