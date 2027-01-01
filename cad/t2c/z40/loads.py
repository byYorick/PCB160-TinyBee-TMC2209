"""Static estimates for the Z40 design; conditional reference masses, N, mm and kg."""
import csv, json, math, sys
from pathlib import Path
import numpy as np
O=Path(__file__).resolve().parent/'out'
def mass_estimate():
    rows=list(csv.DictReader((O/'parts.csv').open(encoding='utf-8-sig'),delimiter=';'))
    _,geo=json.loads((O/'mesh.json').read_text())
    by_name={name:(mat,g,np.array(vs),np.array(fs)) for name,mat,g,mov,vs,fs in geo}
    items=[]
    def add(name,g,m,cen,basis):
        items.append([name,int(g),m,*cen,basis])
    for r in rows:
        n=r['name']; mat,g,v,f=by_name[n]
        if g=='spindle' or n in ('NEMA17','brake','drive_shaft','pilot'):continue
        tri=v[f]
        cen=np.average(tri.sum(axis=1)/4,axis=0,weights=np.linalg.det(tri))
        rho={'A':2.7,'N':8.7,'X':8.7}.get(n[0],7.85) if int(r['custom']) else 7.85
        m=float(r['cm3'])*rho; basis=f'CAD x {rho} g/cm3'
        if n.startswith('MGN12H'):m,basis=54,'assumed truck'
        if n=='coupler':m,basis=17,'assumed coupling'
        if n.startswith('Hall'):m,basis=7,'assumed sensor'
        add(n,int(r['moving']),m,cen,basis)
    add('spindle ER11 tool',1,1200,[0,0,211],'assumed')
    add('motor + brake',0,480,[0,59,377],'assumed')
    add('cable Z',1,100,[0,15,295],'allowance')
    add('cable X',0,100,[0,82,320],'allowance')
    add('4 X trucks',0,216,[0,91,247],'4 x 54 g')
    with (O/'mass.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';',lineterminator='\n');w.writerow(['name','moves_Z','g','x','y','z_at_q0','basis'])
        for n,m,wt,x,y,h,s in items:w.writerow([n,m,round(wt,2),round(x,3),round(y,3),round(h,3),s])
    def subset(which):
        a=np.array([p[2:-1] for p in items if p[1] in which])
        return a[:,0].sum()/1000,np.average(a[:,1:],axis=0,weights=a[:,0])
    return subset([1]),subset([0]),subset([0,1])
if __name__=='__main__':
    (mz,pz),(mf,pf),(mx,px)=mass_estimate()
    print('Z moving kg, centre at q=0',round(mz,3),pz.round(2))
    print('X load incl. Z kg, centre at q=0',round(mx,3),px.round(2))
    g=9.81
    print('Gravity pitch about beam Nm',round(mx*g*(118-px[1])/1000,3))
    from portal_load import estimate
    beam,centre=estimate()
    print('Stationary X kg, gravity incl X carriage N',round(beam,3),round((mx+beam)*g,2))
    # Loads are independent assumptions; feed force, friction and cutting signs vary.
    pitch=2;eta=.25;accel=.5;friction=8;cut=10;lead=2
    rot_inertia=9e-6 # kg m2 (assumption including rotor)
    lift=mz*(g+accel)+cut+friction
    torque=lift*lead/(2*math.pi*eta*1000)
    inertia=rot_inertia*2*math.pi*accel*1000/lead
    print('Lift N, screw Nm, rotation Nm, 2x running torque Nm',*(round(x,4) for x in (lift,torque,inertia,2*(torque+inertia))))
    print('3x ideal static brake Nm',round(3*mz*g*lead/2000/math.pi,4))
    print('Axial stretch um, steel core 5.5, working length 100',round(lift*100*1000/(200000*math.pi*5.5**2/4),3))
    # About the centre of guide blocks: sum torques from COM, screw and tool.
    moment=mz*g*(59-pz[1])+10*(59+222-13.4-92.6)
    print('Pitch Z estimate Nm; equivalent couple N per row at 52',round(moment/1000,3),round(moment/52,2))
    print('Controller steps/mm @200*16, pulses/s at 300mm/min',200*16/lead,200*16/lead*5)
    print('Stop from 5mm/s at 100mm/s2, 50ms reaction, mm',5*.05+5**2/200)
    C=np.array(json.loads((O/'frame_compliance.json').read_text()))
    assert np.allclose(C,C.T,atol=1e-10)
    def T(x,y,h):
        return np.c_[np.eye(3),np.cross(np.eye(3),[x,y,h-92.6]).T/100]
    for x in (0,80,90):
        F=T(*centre).T@[0,0,-beam*g]+T(x,px[1],px[2]).T@[0,0,-mx*g]
        print('Frame only X',x,'gravity um',(T(x,0,92.6)@C@F*1000).round(2),
              'separate 10N um',np.diag(T(x,0,92.6)@C@T(x,0,92.6).T*10000).round(2))
