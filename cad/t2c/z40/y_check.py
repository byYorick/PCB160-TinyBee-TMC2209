"""Verify Y drive STEP independently from the drawings. Compare drilling maps to STEP circles."""
from axis import b,O,cyl
import csv,numpy as np
D=O/'2040'
assembly=b.import_step(D/'Y_Drive.step')
A={q.label:q for q in assembly.children}
assert assembly.is_valid and len(A)==len(assembly.solids())==49
def extent(part):
    a=part.bounding_box()
    return np.array([list(a.min),list(a.max)])
def box(k):return extent(A['YD_'+k])
for n,lo,hi in [('Tr8',-137,163),('606ZZ',-136,-130),('706A',121,127),('706B',127,133),('Inner',119,121),('Outer',133,137.5),('LockM6',137.5,142),('Shaft',166,189),('Coupler',152,177),('Pilot',189,191),('Motor',191,239)]:
    assert np.allclose(box(n)[:,1],[lo,hi]) and np.allclose(box(n).mean(axis=0)[[0,2]],[0,43]),n
assert np.allclose(box('Nut'),[[-23,-10,33],[23,10,69]])
print('Y_Drive 49 solids, shaft 300 mm, axis X0 Z43, coupling 11+11, gap 3 mm')
assert np.isclose(A['YD_FrontCap'].distance_to(A['YD_Tr8']),1)
assert np.isclose(A['YD_Front'].distance_to(A['YD_Tr8']),(13-8)/2)
print('Front cover internal relief verified. Axial end clearance 1 mm')
checks=0
with (D/'Y_Drill.csv').open(encoding='utf-8-sig') as file:
    for name,plane,u,v,d,side,cb,depth in list(csv.reader(file,delimiter=';'))[1:]:
        ij=['XYZ'.index(k) for k in plane];k=3-sum(ij)
        for obj in (['YD_Link_-34','YD_Link_34'] if name=='YD_Link' else [name]):
            shape=A[obj]
            bb=extent(shape)
            uv=bb[0,ij]+[float(u),float(v)]
            at=[(list(e.arc_center)[k],2*e.radius) for e in shape.edges() if e.geom_type==b.GeomType.CIRCLE and np.allclose(np.array(list(e.arc_center))[ij],uv,atol=1e-5,rtol=0)]
            tap=d.startswith('M')
            dia=8.05 if d=='Tr8x2' else float(d.lstrip('M'))
            if dia:assert any(abs(r-dia)<1e-5 for _,r in at),(obj,d,at)
            if depth:
                sign=1 if side=='+' else -1
                entry=bb[int(sign>0),k];stop=entry-sign*float(depth)
                coords=[h for h,r in at if abs(r-(float(cb) if cb else dia))<1e-5]
                assert all(any(abs(h-z)<1e-5 for h in coords) for z in [entry,stop]),(obj,side,u,v,coords,stop)
            checks+=1
print('Y STEP and drilling table agree for',checks,'hole centres including end faces and mirrored positions')
for x,y in [(-18,-128),(18,-128),(-26,115),(26,115)]:
    n='Front' if y<0 else 'Rear'
    for k in (f'YD_Anchor_{n}_{x}',f'Drive_nut_{x}_{y}',f'Drive_washer_{x}_{y}'):
        assert np.allclose(extent(A[k]).mean(axis=0)[:2],[x,y],atol=.02),k
print('4 original through-fastener axes match. Existing washers and nuts retained.')
