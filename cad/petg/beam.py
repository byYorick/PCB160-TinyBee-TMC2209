"""Order-of-magnitude screen of a prismatic beam alone. Units N, mm."""
from math import pi
E,G=69000.,26000.
L=338.
F=10.
arm=174.
print("Ideal tube, no holes or fillets. Simply supported bending, twist blocked at ends.")
print("Section BxHxT / mass at 380 mm, kg / Ix [mm4] / thin-wall J [mm4] / Fz bending and twist [um]")
for b,h,t in [(40,80,2),(40,80,3),(40,80,4),(60,80,3)]:
    I=(b*h**3-(b-2*t)*(h-2*t)**3)/12
    J=4*((b-t)*(h-t))**2*t/(2*(b+h-2*t))
    mass=(b*h-(b-2*t)*(h-2*t))*380*2.7e-6
    for x in (0,80):
        a=L/2+x
        c=L-a
        # Simply supported point force and off-centre torque with ends fixed in torsion.
        bend=F*a*a*c*c/(3*E*I*L)
        twist=F*arm**2*a*c/(G*J*L)
        if x==0:assert abs(bend-F*L**3/(48*E*I))<1e-10
        print('%dx%dx%d %.3f %.0f %.0f | x=%d %.3f %.3f sum %.3f'%(b,h,t,mass,I,J,x,bend*1e3,twist*1e3,(bend+twist)*1e3))
Ic=(30**4-25**4)/12
print('Two independent 30x30x2.5 columns, equal Fx, 182 mm lever from foot, no bracing, ideal clamps, um:',round(1e3*F*182**3/(6*E*Ic),3))
print('Extra tip delta for 0.01 deg rotation of support, um:',round(1e3*arm*pi*.01/180,2))
