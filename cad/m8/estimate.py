"""Approximate PETG volume by voxelising STL along Z and eroding skins. This is not G-code."""
from pathlib import Path
import numpy as np
from scipy.ndimage import minimum_filter1d, distance_transform_edt
import csv, sys, math
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'out'
dx=.4
dz=.2
def mask(filename):
    tri=np.fromfile(filename,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
    h=np.array([dx,dx,dz])
    tri/=h
    dims=np.ceil(tri.max(axis=(0,1))).astype(int)+3
    pts=np.zeros(dims,dtype='uint8')
    tri+=np.array([.500152,.500273,.500037])
    for t in tri:
        a,b,c=t
        u,v=b-a,c-a
        det=u[0]*v[1]-v[0]*u[1]
        if abs(det)<1e-10: continue
        i,j=np.ceil(t.min(axis=0)[:2]).astype(int)
        k,l=np.ceil(t.max(axis=0)[:2]).astype(int)
        if k<=i or l<=j:continue
        x,y=np.ogrid[i:k,j:l]
        p=((x-a[0])*v[1]-(y-a[1])*v[0])/det
        q=((y-a[1])*u[0]-(x-a[0])*u[1])/det
        m,n=np.where((p>=0)&(q>=0)&(p+q<1))
        z=np.ceil(a[2]+p[m,n]*u[2]+q[m,n]*v[2]).astype(int)
        pts[m+i,n+j,z]^=1
    pts=np.cumsum(pts,axis=2,dtype='uint8')%2
    assert not pts[:,:,-1].any()
    return pts
def estimate(name):
    a=mask(base/'STL'/(name+'.stl'))
    V=a.sum()*dx*dx*dz/1000
    # 5 x 0.20 mm top/bottom, 4 x 0.40 mm walls. EDT reused between identical cross-sections.
    centre=minimum_filter1d(a,11,axis=2,mode='constant')
    core=light=0;prior=None
    for i in range(a.shape[2]):
        sl=a[:,:,i]
        if prior is None or not np.array_equal(sl,prior):
            D=distance_transform_edt(sl)
            prior=sl
        core+=((D>4)&centre[:,:,i]).sum()
        light+=((D>3)&centre[:,:,i]).sum()
    vc=core*dx*dx*dz/1000
    vl=light*dx*dx*dz/1000
    # Structural / low load. Reports are material estimates only.
    return V,(V-vc*.8)*1.27,(V-vl*.88)*1.27
rows=list(csv.reader((base/'print.csv').open(encoding='utf-8-sig'),delimiter=';'))[1:]
totals=[0.,0.,0.]
for name,count,x,y,z,vol,surface in rows:
    V,heavy,light=estimate(name)
    assert abs(V/float(vol)-1)<.035,(name,V,vol)
    chosen=heavy if not name.startswith("01") else heavy-0.08*(V*1.27-heavy)/0.80
    print(name,count,'x',round(V,2),'cm3; g/pc',round(heavy,1),round(light,1),round(chosen,1),flush=True)
    totals=np.add(totals,np.array([heavy,light,chosen])*int(count))
print('g for all parts; 4 walls 20%, 3 walls 12%, selected (4 walls, base 12%, uprights 20%):',totals.round(1))
