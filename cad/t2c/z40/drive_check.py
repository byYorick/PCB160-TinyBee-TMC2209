"""Re-read assembly, validate X bearing datums, printed exit and all rail centres."""
from axis import b,O,cyl,write_step
import numpy as np
from collections import Counter
D=O/'2040'
stl=D/'Right_X.stl'
tri=np.fromfile(stl,dtype=[('n','<3f4'),('pts','<9f4'),('attr','<u2')],offset=84)['pts'].reshape(-1,3,3)
assert np.allclose(tri.min((0,1)),[0,0,0]) and np.allclose(tri.max((0,1)),[68,280,295])
edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for t in tri for a,b in zip(t,np.roll(t,-1,axis=0)))
assert set(edges.values())=={2}
v=tri.reshape(-1,3)
r=np.linalg.norm(v[:,1:]-[253,277],axis=1)
assert np.isclose(r.min(),7,atol=1e-4) and (abs(r-7)<1e-4).sum()>60
print('Right_X.stl closed, XYZ 68x280x295, local shaft Y253 Z277, radius 7 mm',flush=True)
machine=b.import_step(O/'PCB160_R01_Z40.step')
A={q.label:q for q in machine.children}
def extent(n):
    bb=A[n].bounding_box()
    return np.array([list(bb.min),list(bb.max)])
def center(n):return extent(n).mean(axis=0)
for n in ('X_Tr8','X_706A','X_706B','X_606ZZ','X_Coupler','X_Pilot','X_MotorShaft','X_NEMA17','X_Housing_-1','X_Housing_1'):
    assert np.allclose(center(n)[1:],[113,247]),n
for n,x1,x2 in [('X_Tr8',-178,222),('X_Coupler',211,236),('X_MotorShaft',225,248)]:
    assert np.allclose(extent(n)[:,0],[x1,x2])
for n,diam in [('03_Right',14),('X_Flange',23),('XN',8.05)]:
    assert any(e.geom_type==b.GeomType.CIRCLE and abs(e.radius*2-diam)<1e-5 and
               np.allclose(list(e.arc_center)[1:],[113,247]) for e in A[n].edges()),n
    assert A[n].distance_to(cyl('x',0,113,247,diam-.02,610))>.009,n
print('Shaft and bearings coaxial Y113 Z247. Coupling engagement 11+11, shaft gap 3. Through bore Ø14 and flange Ø23.')
for k in (0,1):
    for profile,rail,strip,i,j,qty in [
        (f'X_2040_{212+70*k}',f'X_guide_{212+70*k}',None,2,0,14),
        (f'Profile_{k}',f'Rail_{k}',None,0,1,12)]:
        mid=center(profile)[i]
        assert np.allclose(extent(profile)[:,i],[mid-20,mid+20])
        names=(rail,) if strip is None else (rail,strip)
        for n in names:
            assert abs(center(n)[i]-mid)<1e-5
            coords=set()
            for e in A[n].edges():
                radius=1.5 if n==strip else 1.75
                if e.geom_type==b.GeomType.CIRCLE and abs(e.radius-radius)<1e-5:
                    u=list(e.arc_center)
                    assert abs(u[i]-mid)<1e-5
                    coords.add(round(u[j],5))
            assert len(coords)==qty and np.allclose(sorted(coords),np.arange(qty)*25-(qty-1)*12.5),(n,coords)
        if strip is None:
            if rail.startswith('X_'):
                assert abs(extent(rail)[1,1]-extent(profile)[0,1])<1e-5
            else:
                assert abs(extent(rail)[0,2]-extent(profile)[1,2])<1e-5
        print(profile,rail,strip or 'profile',qty,'coincident hole centres, 20/20 mm')
parts=[o for n,o in A.items() if n.startswith(('X_Tr8','X_70','X_606','X_Housing','X_Cover','X_Lid','X_Coupler','X_Shim','X_Ext','X_Elbow','X_Flange','X_NEMA','X_Pilot','X_Motor','X_Lock','X_Spacer','X_Collar','X_Cheek_1','XN','travelnut_'))]
for q in parts:q.parent=None
write_step(b.Compound(children=parts,label='PCB160_X_Drive'),D/'X_Drive.step')
check=b.import_step(D/'X_Drive.step')
assert check.is_valid and len(check.solids())==len(parts)
print('X_Drive.step',len(parts),'solids, readback OK')
# Check the drilling table against circular edges in the assembled STEP,
# including mirrored cheeks, blind end taps and counterbore entry faces.
import csv
variants={'Y_Riser':['Y_Riser_0','Y_Riser_1'],
          'Foot_40':['X_Foot_-1','X_Foot_1']}
cache={}
matches=0
with (D/'Drill.csv').open(encoding='utf-8-sig') as file:
    for name,plane,u,v,d,cb,depth,face in list(csv.reader(file,delimiter=';'))[1:]:
        ij=['XYZ'.index(k) for k in plane]
        k=3-sum(ij)
        for obj in variants.get(name,[name]):
            if obj not in cache:
                cache[obj]=(extent(obj),[(np.array(list(e.arc_center)),2*e.radius) for e in A[obj].edges() if e.geom_type==b.GeomType.CIRCLE])
            bb,holes=cache[obj]
            uv=bb[0,ij]+[float(u),float(v)]
            at=[(p[k],diam) for p,diam in holes if np.allclose(p[ij],uv,atol=1e-5,rtol=0)]
            assert any(abs(diam-float(d.lstrip('M')))<1e-5 for _,diam in at),(obj,u,v,d,at)
            if cb or 'CAD' in depth:
                sign=1 if face in ('верх','тыл','справа') else -1
                entry=bb[int(sign>0),k]
                stop=entry-sign*float(depth.split()[0].replace(',','.'))
                coords=[h for h,r in at if abs(r-float(cb or d.lstrip('M')))<1e-5]
                assert all(any(abs(h-z)<1e-5 for h in coords) for z in [entry,stop]),(obj,face,u,v,coords,stop)
            matches+=1
print(matches,'XY drilling positions checked against STEP')
