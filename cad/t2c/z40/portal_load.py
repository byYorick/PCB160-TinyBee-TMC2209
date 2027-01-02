"""Stationary X mass and simple bending sensitivity. Slot model is a nominal envelope."""
import numpy as np
from pathlib import Path
import gzip,json
O=Path(__file__).resolve().parent/'out'
def estimate():
    pal,items=json.loads(gzip.decompress((O/'2040'/'scene.json.gz').read_bytes()))
    mass=[];centres=[]
    for n,m,g,vs,fs in items:
        if not n.startswith('X_') or n.startswith('X_block'):continue
        rho=2.7 if m in ('spacer','profile','web','alu','teal') else 7.85
        t=np.array(vs)[np.array(fs)]-[0,118,222]
        V=np.linalg.det(t)/6
        centre=np.average(t.sum(axis=1)/4,axis=0,weights=V)+[0,118,222]
        mass.append({'X_NEMA17':.35,'X_Pilot':0,'X_MotorShaft':0,'X_Coupler':.017}.get(n,abs(V.sum())*rho/1e6))
        centres.append(centre)
    assert len(mass)==166
    return sum(mass),np.average(centres,axis=0,weights=mass)
if __name__=='__main__':
    m,c=estimate()
    print('Stationary X from assembly mesh kg, centre mm',round(m,4),c.round(2))
    # Integral of z² dA for each slot polygon on the section perpendicular to X.
    poly=np.array([(-3,1),(3,1),(3,-2.2),(5,-2.2),(5,-4),(2,-7.8),(-2,-7.8),(-5,-4),(-5,-2.2),(-3,-2.2)],float)
    poly[:,1]=np.minimum(poly[:,1],0)
    def props(pts):
        u,v=pts.T;a,b=np.roll(pts,-1,axis=0).T
        cross=u*b-v*a
        return np.abs([cross.sum()/2,((v*v+v*b+b*b)*cross).sum()/12])
    A,I=np.array([40*20,20*40**3/12])-4*props(poly[:,::-1]+[0,10])-2*props(poly+[0,20])-2*np.pi*np.array([2.1**2,2.1**4/4+100*2.1**2])
    print('Representative T-slot area mm2, I for vertical bending mm4',round(A,2),round(I,1))
    from loads import mass_estimate
    L=345;F=mass_estimate()[2][0]*9.81;E=69000
    print('Simply supported vertical bending only, span 345 mm. Midspan Z load',round(F,2),'N')
    for name,i in [('independent beams, equal load',2*I),('perfectly coupled beams, ignoring web area',2*(I+A*35**2)),('ideal with full solid rear plate, no holes',2*(I+A*35**2)+8*110**3/12),('old 40x80x3 tube',(40*80**3-34*74**3)/12)]:
        print(name,'I mm4',round(i,1),'deflection um',round(1000*F*L**3/(48*E*i),2))
    print('Ignores torsion, rail stiffness, partial web, connection slip, extrusion variance, support flexibility and dynamics.')

    thrust=10+8+0.5*F/9.81
    torque=thrust*.002/(2*np.pi*.25)
    # Same provisional total rotor + screw + coupling inertia as for Y and Z.
    J=9e-6
    spin=J*2*np.pi*.5/.002
    print('X at 0.5 m/s², 10 N cutting, 8 N friction, efficiency .25. Thrust N',round(thrust,2),'quasistatic Nm',round(torque,4),'inertia Nm',round(spin,4),'3x operating Nm',round(3*(torque+spin),4))
    print('Tr8x2 200 full steps x 16 microsteps = 1600 pulses/mm. 600/1200 mm/min = 300/600 rpm. Verify the inertia assumption and motor curve.')
