"""Extract upper tie/column interface from the actual exported STEP. Flat faces down."""
from pathlib import Path
from collections import Counter
import cadquery as cq
import numpy as np
out=Path(__file__).resolve().parent/'out'
parts=cq.importers.importStep(str(out/'R01P_frame.step')).solids().vals()
coupons=[]
for x,angle,offset in [(148,-90,0),(169,90,36)]:
    half,=[s for s in parts if abs(s.BoundingBox().xmin-x)<.01
           and abs(s.BoundingBox().xlen-21)<.01 and abs(s.BoundingBox().zlen-181.7)<.01]
    coupon=half.intersect(cq.Solid.makeBox(23,48,28,cq.Vector(x-1,147,131)))
    coupon=coupon.rotate((0,0,0),(0,1,0),angle)
    b=coupon.BoundingBox()
    coupon=coupon.translate((offset-b.xmin,-b.ymin,-b.zmin))
    assert coupon.isValid() and len(coupon.Solids())==1
    coupons.append(coupon)
s=cq.Compound.makeCompound(coupons)
path=out/'00_Fit_pair.stl'
s.exportStl(str(path),tolerance=.03,angularTolerance=.12)
a=np.fromfile(path,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
edges=Counter((tuple(t[i]),tuple(t[(i+1)%3])) for t in a for i in range(3))
assert all(n==1 and edges[(v,u)]==1 for (u,v),n in edges.items())
assert np.linalg.det(a).sum()>0
print('Fit pair dimensions mm',np.ptp(a.reshape(-1,3),axis=0).round(2),'solid g',round(s.Volume()/1000*1.27,2))
