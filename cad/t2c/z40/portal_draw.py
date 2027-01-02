"""XY drilling maps. DXF in mm viewed from above (foot/riser) or from -Y (web/cheek)."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle,Polygon
import ezdxf,csv,math
O=Path(__file__).parent/'out'/'2040'
patterns={}
def holes(part,w,h,xs,ys,diam,cb=0,depth=0,side=''):
    r=patterns.setdefault(part,(w,h,[]))[2]
    for x in xs:
        for y in ys:r.append((x,y,diam,cb,depth,side))
holes('Foot_40',40,40,[9.5,30.5],[20],6.8,11.5,6.4,'верх')
holes('Foot_40',40,40,[9.5,30.5],[34],5.5,9.5,5.5,'низ')
for s in [-1,1]:
    cheek='X_Cheek_'+str(s)
    holes(cheek,40,110,[20],[10],5.5,9.5,5.6,'тыл')
    holes(cheek,40,110,[9.5,30.5],[100],5.5,9.5,5.6,'тыл')
    holes(cheek,40,110,[9.5,30.5],[30,80],5.5,*((9.5,5.6,'тыл') if s<0 else ()))
    holes(cheek,40,110,[6.5,18.5] if s>0 else [26.5,34.5],[45,65],3.4,6.2,3.2,'тыл')
    holes('X_Lid_'+str(s),26,26,[13],[13],12)
    holes('X_Lid_'+str(s),26,26,[4,22],[6.5,19.5],3.4)
holes('X_Web',280,110,range(15,266,50),[10,30,80,100],5.5,10.5,3.6,'тыл')
holes('X_Strip',350,40,[12.5+i*25 for i in range(14)],[20],3,side='M3')
holes('X_Strip',350,40,range(25,326,50),[10,30],3.4,6.2,3.2,'перед')
holes('Y_Top',40,300,[20],[12.5+i*25 for i in range(12)],3,side='M3')
holes('Y_Top',40,300,[10,30],range(25,276,50),3.4,6.2,3.2,'верх')
holes('Y_Riser',40,280,[20],[18,101,179,262],5,side='M5')
holes('Y_Riser',40,280,[10,30],range(40,241,50),5.5,9.5,5.6,'низ')
holes('X_Extension',100,100,[9.5,30.5],[25,75],5.5,10.5,4.6,'тыл')
holes('X_Extension',100,100,[93.5],[25,50,75],4.5,8,4.5,'тыл')
holes('X_Shim',40,80,[9.5,30.5],[15,65],5.5)
holes('X_Flange',60,60,[31],[30],23)
holes('X_Flange',60,60,[15.5,46.5],[14.5,45.5],3.5,6.2,3.2,'слева')
with (O/'Drill.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f,delimiter=';',lineterminator='\n')
    writer.writerow(['Деталь','Плоскость и оси','U','V','Ø прохода или резьба','Ø цековки','Глубина выборки или резьбы','Сторона'])
    for n,(w,h,pts) in patterns.items():
        doc=ezdxf.new('R2010');doc.units=4;m=doc.modelspace()
        for layer,num in [('OUTLINE',7),('THROUGH',5),('TAP_NOMINAL',6),('BORE_MINUS',3),('BORE_PLUS',1)]:doc.layers.add(layer,color=num)
        m.add_lwpolyline([(0,0),(w,0),(w,h),(0,h)],close=True,dxfattribs={'layer':'OUTLINE'})
        plane='XY' if n.startswith(('Foot','Y_')) else 'YZ' if n.startswith(('X_Flange','X_Lid')) else 'XZ'
        for i,(x,y,d,c,t,side) in enumerate(pts):
            assert min(x,y,w-x,h-y)>max(d,c)/2
            assert all(math.hypot(X-x,Y-y)>(max(c,d)+max(C,D))/2 for X,Y,D,C,_,_ in pts[:i])
            tap=side.startswith('M')
            m.add_circle((x,y),d/2,dxfattribs={'layer':'TAP_NOMINAL' if tap else 'THROUGH'})
            if c:m.add_circle((x,y),c/2,dxfattribs={'layer':'BORE_MINUS' if side in ('низ','перед','слева') else 'BORE_PLUS'})
            writer.writerow([n,plane,x,y,side if tap else d,c or '',t or '','сквозная' if tap else side])
        if n.startswith('X_Cheek'):
            for x in (9.5,30.5):writer.writerow([n,'XY',x,6,'M5','','19 CAD','низ'])
        if n=='X_Flange':
            for z in [5,30,55]:writer.writerow([n,'XZ',4,z,'M4','','15 CAD','тыл'])
        fpath=O/(n+'.dxf');doc.saveas(fpath)
        rr=ezdxf.readfile(fpath)
        assert not rr.audit().has_errors
    for s,w,xx in [(-1,16,[4,12]),(1,22,[5,17])]:
        name='X_Housing_'+str(s)
        face='справа' if s>0 else 'слева'
        for x in xx:
            for z in [3,23]:writer.writerow([name,'XZ',x,z,'M3','','9 CAD','тыл'])
        for y in [4,22]:
            for z in [6.5,19.5]:writer.writerow([name,'YZ',y,z,'M3','','10,5 CAD',face])
        writer.writerow([name,'YZ',13,13,13,17,12 if s>0 else 6,face])
print(len(patterns),'XY maps checked')
ink='#163941';teal='#08766f';orange='#ad4a10';blue='#30679e'
fig=plt.figure(figsize=(14,9),facecolor='white')
def title(x,y,t,k=14,col=ink):
    fig.text(x,y,t,fontsize=k,color=col,weight='bold' if k>=14 else 'normal')
def panel(pos,lim):
    global ax
    ax=fig.add_axes(pos);ax.axis('off');ax.set_aspect('equal')
    ax.set_xlim(lim[:2]);ax.set_ylim(lim[2:])
def box(x,y,w,h,c):ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ink,lw=.85))
def lab(x,y,t,col=ink,k=11):ax.text(x,y,t,color=col,fontsize=k,ha='center',va='center')
def dim(x,y1,y2,t):
    ax.annotate('',(x,y1),(x,y2),arrowprops=dict(arrowstyle='<->',color=teal,shrinkA=0,shrinkB=0))
    lab(x+12,(y1+y2)/2,t,teal)
title(.04,.94,'PCB160    /    R01     •     ОСЬ X',15,teal)
title(.04,.881,'Рельсы по центру полки 40 мм',26)
title(.04,.836,'Вид спереди    ·    Привод справа    ·    Каретки и стойки скрыты    ·    Размеры в мм',12)
panel([.025,.49,.95,.32],[-217,312,181,310])
for z in [212,282]:
    box(-194,z-20,388,40,'#b3c9ce');box(-175,z-20,350,40,'#e1ecec')
    for h in [z-10,z+10]:
        for x in range(-150,151,50):ax.add_patch(Circle((x,h),2.6,fc=teal))
    box(-175,z-6,350,12,'#89a4b8')
    for i in range(14):ax.add_patch(Circle((-162.5+25*i,z),2,fc=ink))
    for h in [z-20,z,z+20]:ax.plot([-210,-175],[h,h],c=teal,lw=.6)
    for h in (z-20,z):dim(-208,h,h+20,'20')
box(-178,243,340,8,'#8e9ba8');box(162,244,64,6,'#8e9ba8')
box(222,244.5,28,5,'#8e9ba8')
for x,w in [(-174,20),(154,26)]:box(x,234,w,26,'#678995')
box(-15,235,30,24,'#f5b556');lab(0,247,'XN')
box(211,237.5,25,19,'#21988f');box(242,217,8,60,'#4e928e');box(250,226,48,42,ink)
lab(274,247,'NEMA 17','white',10)
dim(199,232,262,'')
lab(206,255,'30',teal)
lab(-88,256,'Tr8×2',orange)
title(.04,.442,'Сечение по винту X',15,teal)
panel([.035,.10,.245,.31],[68,156,182,312])
for h in (212,282):
    box(106,h-20,20,40,'#c7d7db');box(98,h-20,8,40,'#82c4b8');box(90,h-6,8,12,'#809aaf')
    for z in [h-10,h+10]:box(106,z-3,6,6,'white')
    ax.plot([82,129],[h,h],ls='--',color=teal,lw=.7)
    lab(116,h,'2040',ink,9)
box(126,192,8,110,'#758f9b');box(85,235,38,24,'#ffc473')
ax.add_patch(Circle((113,247),4,fc=ink));lab(96,247,'XN')
dim(139,212,282,'70')
title(.313,.442,'Фланец 60 × 60 × 8',15,teal)
panel([.316,.12,.19,.28],[-3,63,-3,63])
box(0,0,60,60,'#e0efed')
for x,y,d,c,t,_ in patterns['X_Flange'][2]:
    ax.add_patch(Circle((x,y),d/2,fc='white',ec=ink))
    if c:ax.add_patch(Circle((x,y),c/2,fc='none',ec=teal))
lab(31,30,'Ø23')
ax.plot([31,31],[0,60],ls='--',c=orange,lw=.7)
title(.30,.09,'Ось Y = 31, Z = 30 от угла',11)
title(.30,.057,'Вид справа  ·  Сетка 31 × 31',11)
title(.55,.442,'Контроль сборки',15,teal)
for i,t in enumerate(['Профили X длиной 388. Оси рельсов Z = 212 и 282.','Между профилями 30. Высота гайки 24, зазоры 3 + 3.','Винт по Y = 113, Z = 247. В правой стойке проход Ø14.','Рельсы Y и профили соосны по X = −72 и +72.','Планки 40 × 8 крепятся к обоим пазам каждого профиля.','Резьба M3 по центру планки. Шаг 25, от края 12,5.','Перед обработкой сверить размеры мотора и опор.']):
    title(.55,.38-.05*i,t,11,orange if i==6 else ink)
fig.savefig(O/'XY_2040.png',dpi=150)
