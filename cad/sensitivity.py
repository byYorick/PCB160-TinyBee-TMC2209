"""R01. Сравнение идеализированных расчётных случаев без назначения режимов."""
from math import pi,sqrt
# Первая форма изгиба однородной консоли. Метры, кг, Па.
for L in (.270,.300,.330):
    values=[]
    for d in (.0055,.006,.0065):
        omega=1.875104**2*sqrt(200e9/7850)*d/(4*L**2)
        values.append(round(omega*60/(2*pi)))
    print('L mm',round(1000*L),'first mode rpm for 5.5/6.0/6.5 mm',*values)
# Н, мм, Н/мм². Рассматриваем один эффект за раз.
E,G=69000,26000
P,L,e,h=10,350,174,182
delta=.01
print('beam I required mm4',round(P*L**3/(48*E*delta)))
print('beam torsion J required mm4',round(P*e**2*L/(4*G*delta)))
print('one of two posts I required mm4',round(P*h**3/(6*E*delta)))
# Условный пролёт от центра крайней каретки до точки приложения силы
for name,a in [('X',90-72),('Y',90-28)]:
    I=20*12**3/12
    print('strip',name,'a mm',a,'deflection mm',round(P*a**3/(3*E*I),5))
