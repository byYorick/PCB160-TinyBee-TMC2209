"""R02: exact common volumes at 27 poses + conservative swept bbox screening."""
from pathlib import Path
import cadquery as cq
from itertools import product,combinations
import json,math,sys
root=Path(__file__).resolve().parent
out=root/'out'
palette,scene=json.loads((out/'scene.json').read_text())
parts={}
for n,c,g,*_ in scene:
    p=cq.Shape.importBrep(str(out/(n+'.brep')))
    for k,s in enumerate(p.Solids()):
        b=s.BoundingBox()
        parts[n,k]=(s,g,(b.xmin,b.ymin,b.zmin),(b.xmax,b.ymax,b.zmax))
print("3 x 3 x 3 axis samples. Tool removed for full Z. Tool mounted dry range -6,0,20.")
print('Solids',len(parts),'objects',len(scene),flush=True)
def axes(g):return (g in ('x','z'),g in ('table','stock'),g=='z')
count=0
collisions=[]
swept=set()
for (ka,(a,ga,lo,hi)),(kb,(b,gb,low,high)) in combinations(parts.items(),2):
    disp=[(i-j)*r for i,j,r in zip(axes(ga),axes(gb),(90,90,20))]
    if any(min(h2-l1,h1-l2)+abs(d)<1e-5 for l1,h1,l2,h2,d in zip(lo,hi,low,high,disp)):continue
    poses=list(product(*[(-v,0,v) if v else (0,) for v in disp]))
    # Full 40 mm stroke checked without tool. With it, dry demo Z range is -6..20.
    if {ka[0],kb[0]} & {"Bit_shank","V_tip"} and disp[2]:
        poses=[(x,y,(-6 if disp[2]>0 else 6) if z==-disp[2] else z) for x,y,z in poses]
    if len(poses)>1:swept.add(tuple(sorted([ka[0],kb[0]])))
    for v in poses:
        if any(min(h2-l1-t,h1-l2+t)<1e-5 for l1,h1,l2,h2,t in zip(lo,hi,low,high,v)):continue
        count+=1
        vol=a.translate(v).intersect(b).Volume()
        if vol>1e-4:
            print('OVERLAP',ka,kb,'relative shift',v,'mm3',round(vol,4),flush=True)
            collisions.append((ka,kb))
print('AABB + exact common volume where necessary. Different relative pose tests:',count)
print('Overlapping positive volumes over 0.0001 mm3:',len(collisions))
print('Swept AABB candidates (can include intentional mating surfaces):')
for pair in sorted(swept): print(' / '.join(pair))
assert not collisions
# Negative control: overtravel at qZ=-20 would cut 5 mm deep into the POM at center.
assert parts["V_tip",0][0].translate((0,0,-20)).intersect(parts["POM_spoilboard",0][0]).Volume()>0
print("Negative control OK: rejected Z=-20 with tool fitted.")
