from pathlib import Path
import numpy as np
from collections import Counter
import cadquery as cq
for d in [Path('build'),Path('build160')]:
    for p in (d/'STL').glob('*.stl'):
        a=np.fromfile(p,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
        e=Counter((tuple(t[i]),tuple(t[(i+1)%3])) for t in a for i in range(3))
        assert all(n==1 and e[(v,u)]==1 for (u,v),n in e.items())
        assert np.linalg.det(a).sum()>0
        print(p, np.ptp(a.reshape(-1,3),axis=0).round(2))
    a=cq.importers.importStep(str(next(d.glob('*.step'))))
    print(d,len(a.solids().vals()))
    assert all(v.isValid() for v in a.solids().vals())
