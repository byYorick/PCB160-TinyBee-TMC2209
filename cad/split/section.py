"""Comparison of ideal closed column sections only. N and mm."""
def section(side,t):
    return (side**4-(side-2*t)**4)/12
E=69000
old=section(30,2.5)
new=section(40,3)
# R01-P used an effective 182 mm column. Split uses a 212 mm column.
print('Ideal square tube, no holes. E =', E, 'N/mm^2. End load, ideal clamp, no brace.')
for name,side,t,h in [('R01-P',30,2.5,182),('R01 Split',40,3,212)]:
    I=section(side,t)
    stiffness=3*E*I/h**3
    print(name,'I mm^4',round(I,1),'length mm',h,'k N/mm',round(stiffness,1))
print('EI ratio',round(new/old,3),'k ratio incl. height',round(new/old*(182/212)**3,3))
print('Excludes joints, contact clearances, fastener preload, PETG, spindle and dynamic forces.')
