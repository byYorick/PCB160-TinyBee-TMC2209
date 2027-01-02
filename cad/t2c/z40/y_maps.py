"""Drilling views and load estimates for the Y-drive. Dimensions in millimetres."""
from pathlib import Path
import math,csv,gzip,json,ezdxf
import numpy as np
O=Path(__file__).parent/'out'
D=O/'2040'
rows=[]
def view(name,axes,w,h):
    global drawing,m,part,size,plane
    part='YD_'+name
    size=(w,h);plane=axes
    drawing=ezdxf.new('R2010');drawing.units=4
    m=drawing.modelspace()
    for layer,color in [('OUTLINE',7),('THROUGH',5),('TAP_NOMINAL',6),('BORE_MINUS',3),('BORE_PLUS',1),('TR8_NOMINAL',2)]:
        drawing.layers.add(layer,color=color)
    m.add_lwpolyline([(0,0),(w,0),(w,h),(0,h)],close=True,dxfattribs={'layer':'OUTLINE'})
def holes(xs,ys,d,side='through',depth='',bore=''):
    for x in xs:
        for y in ys:
            tap=isinstance(d,str)
            dia=8.05 if d=='Tr8x2' else float(d[1:]) if tap else d
            assert min(x,y,size[0]-x,size[1]-y)>max(dia,bore or 0)/2
            layer='BORE_PLUS' if side=='+' else 'BORE_MINUS'
            if d:m.add_circle((x,y),dia/2,dxfattribs={'layer':'TR8_NOMINAL' if d=='Tr8x2' else 'TAP_NOMINAL' if tap else 'THROUGH'})
            if bore:m.add_circle((x,y),bore/2,dxfattribs={'layer':layer})
            rows.append([part,plane,x,y,d,side,bore,depth])
def save():
    path=D/(part+'_'+plane+'.dxf')
    drawing.saveas(path)
    assert not ezdxf.readfile(path).audit().has_errors
for name,w,h,s,centre,baseY,anchor,depth in [('Front',50,20,'-',25,8,18,6),('Rear',80,25,'+',40,7,26,12)]:
    view(name,'XY',w,h)
    holes([centre-anchor,centre+anchor],[baseY],5.5,'+',8,9.5)
    save()
    view(name,'XZ',w,45)
    holes([centre],[27],13,s,depth,17)
    holes([centre-9,centre+9],[20.5,33.5],'M3',s,11)
    if name=='Rear':holes([6,74],[14,34],'M5','+',17)
    save()
    view(name+'Cap','XZ',26,26)
    holes([4,22],[6.5,19.5],3.4)
    if name=='Front':holes([13],[13],0,'+',4,12)
    else:holes([13],[13],12)
    save()
view('Flange','XZ',80,50)
holes([40],[27],23)
holes([24.5,55.5],[11.5,42.5],3.5,'-',3.2,6.2)
holes([6,74],[14,34],5.5,'+',6,9.5)
save()
view('Link','XZ',12,30)
holes([6],[5,25],5.5)
save()
view('Nut','XZ',46,36)
holes([23],[10],'Tr8x2')
save()
view('Nut','XY',46,20)
holes([5,41],[10],'M4','+',16)
save()
with (D/'Y_Drill.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';',lineterminator='\n')
    w.writerow(['Деталь','Плоскость','U','V','Ø сквозной или номинал резьбы','Сторона','Ø выборки','Глубина выборки или резьбы'])
    w.writerows(rows)
print('Y drilling table',len(rows),'positions before duplicating two identical spacers, 10 DXF views')
# Nominal mass with the workpiece, no clamps, cables or extraction equipment.
mass=0
for n,m,g,vs,fs in json.loads(gzip.decompress((D/'scene.json.gz').read_bytes()))[1]:
    if g!='Y':continue
    vol=abs(np.linalg.det(np.array(vs)[np.array(fs)]).sum()/6e6)
    kg=vol*{'Table_215x210':2.7,'POM_spoilboard':1.41,'FR4_blank':1.9,'YD_Nut':8.7}.get(n,7.85)
    if n.startswith('Ytruck_'):kg=.054
    mass+=kg
    print(n,round(kg,4),'kg')
a=.5;eta=.25;lead=.002;cut=10;drag=8
F=mass*a+cut+drag
J=9e-6 # assumed total, kg m²
T=F*lead/(2*math.pi*eta);accel=J*2*math.pi*a/lead
print('Y moving mass kg',round(mass,3),'thrust N',round(F,2),'quasistatic Nm',round(T,4),'inertia Nm',round(accel,4),'2x operating Nm',round(2*(T+accel),4))
# Euler-Bernoulli plain steel core, pinned ends at bearing centres. No radial loading.
d=.0055;L=.26;E=2e11;rho=7850;I=math.pi*d**4/64;A=math.pi*d**2/4
rpm=30*math.pi/L**2*math.sqrt(E*I/(rho*A))
print('Ideal first bending speed rpm',round(rpm),'Euler buckling N',round(math.pi**2*E*I/L**2),'axial stretch um',round(F*L/(E*A)*1e6,2))
print('Single-start 2 mm pitch. 600 and 1200 mm/min => 300 and 600 rpm; 16 and 32 kHz at 3200 pulses/rev.')
