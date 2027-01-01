"""Small fit sample from the actual front right joint. Keep the two halves loose."""
from pathlib import Path
from collections import Counter
import cadquery as cq
import numpy as np

out = Path(__file__).resolve().parent / 'out'
crop = cq.Solid.makeBox(99, 51, 47, cq.Vector(104,-77,-31))
pieces = []
for name, offset, gap in [('01_Base',(-140,-140,-30),0), ('03_Right',(134,-140,-30),14)]:
    obj, = cq.importers.importStep(str(out/(name+'.step'))).solids().vals()
    sample, = obj.translate(offset).intersect(crop).Solids()
    assert sample.isValid() and sample.Volume()>0
    pieces.append(sample.translate((-104+gap,77,30)))
    print(name, round(sample.Volume()/1000,2),'cm3')

coupons = cq.Compound.makeCompound(pieces)
assert pieces[0].distance(pieces[1]) > 7.9
path = out/'00_Fit_M8.stl'
coupons.exportStl(str(path),tolerance=.025,angularTolerance=.11)
a=np.fromfile(path,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
for subset in [a[a[:,:,0].max(axis=1)<40],a[a[:,:,0].min(axis=1)>40]]:
    edges=Counter((tuple(t[i]),tuple(t[(i+1)%3])) for t in subset for i in range(3))
    assert all(cnt==1 and edges[(v,u)]==1 for (u,v),cnt in edges.items())
    assert np.linalg.det(subset).sum()>0 and abs(subset[:,:,2].min())<.001
assert np.allclose(np.ptp(a.reshape(-1,3),axis=0),[112,51,46],atol=.02)
print('Two watertight test pieces. Combined size 112 x 51 x 46 mm.')
