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
holes('Cheek_80',40,80,[9.5,30.5],[30,50,70],5.5,9.5,6,'тыл')
holes('Cheek_80',40,80,[20],[10],5.5,9.5,6,'тыл')
holes('Web_388',388,80,range(69,320,50),[10,30,50,70],5.5,10.5,4,'тыл')
holes('Web_388',388,80,[11,32,356,377],[30,50,70],5.5)
holes('Web_388',388,80,[21.5,366.5],[10],5.5)
holes('Riser_280',40,280,[30],[18,101,179,262],5.6)
with (O/'Drill.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f,delimiter=';',lineterminator='\n')
    writer.writerow(['Деталь','Вид','X','Y или Z','Ø прохода или резьба','Ø цековки','Глубина выборки','Сторона'])
    for n,(w,h,pts) in patterns.items():
        doc=ezdxf.new('R2010');doc.units=4;m=doc.modelspace()
        for layer,num in [('OUTLINE',7),('THROUGH',5),('BORE_MINUS',3),('BORE_PLUS',1)]:doc.layers.add(layer,color=num)
        m.add_lwpolyline([(0,0),(w,0),(w,h),(0,h)],close=True,dxfattribs={'layer':'OUTLINE'})
        above=n.startswith(('Foot','Riser'))
        for i,(x,y,d,c,t,side) in enumerate(pts):
            assert min(x,y,w-x,h-y)>max(d,c)/2
            assert all(math.hypot(X-x,Y-y)>(max(c,d)+max(C,D))/2 for X,Y,D,C,_,_ in pts[:i])
            m.add_circle((x,y),d/2,dxfattribs={'layer':'THROUGH'})
            if c:m.add_circle((x,y),c/2,dxfattribs={'layer':'BORE_MINUS' if side=='низ' else 'BORE_PLUS'})
            writer.writerow([n,'сверху' if above else 'спереди',x,y,d,c or '',t or '',side])
        if n=='Cheek_80':
            for x in (9.5,30.5):writer.writerow([n,'торец снизу, Y от передней грани',x,6,'M5','','19 CAD','низ'])
        fpath=O/(n+'.dxf');doc.saveas(fpath)
        rr=ezdxf.readfile(fpath)
        assert not rr.audit().has_errors
# Assembled cross sections
ink='#163941';teal='#08766f';orange='#be501a';blue='#30679e'
fig=plt.figure(figsize=(14,9),facecolor='white')
ax=fig.add_axes([.03,.026,.94,.94]);ax.axis('off');ax.set_aspect('equal')
ax.set_xlim(-4,504);ax.set_ylim(-1,325)
def rect(x,y,w,h,fc='#e7f2ef',ec=ink):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=1.15))
def txt(x,y,t,col=ink,size=11,bold=False,ha='left'):
    ax.text(x,y,t,color=col,fontsize=size,weight='bold' if bold else 'normal',ha=ha,va='center')
def dim(x,y,X,Y,t):
    ax.annotate('',(x,y),(X,Y),arrowprops=dict(arrowstyle='<->',color=teal,shrinkA=0,shrinkB=0))
    ax.text((x+X)/2,(y+Y)/2,t,color=teal,fontsize=10,ha='center',va='center',rotation=90 if x==X else 0,bbox=dict(fc='white',ec='none',pad=1.1))
def section(x,y,vertical):
    def xy(a,b):return (x+b*2,y+a*2) if vertical else (x+a*2,y+b*2)
    def poly(pts,c):ax.add_patch(Polygon([xy(u,v) for u,v in pts],fc=c,ec=ink,lw=.85))
    poly([(0,0),(40,0),(40,20),(0,20)],'#dce5eb')
    for u in (10,30):
        for v,s in [(0,1),(20,-1)]:
            poly([(u+a,v+s*b) for a,b in [(-3,0),(3,0),(3,2.2),(5,2.2),(5,4),(2,7.8),(-2,7.8),(-5,4),(-5,2.2),(-3,2.2)]],'white')
        ax.add_patch(Circle(xy(u,10),4.2,ec=ink,fc='white'))
    if vertical:
        rect(x-16,y+8,16,24,'#8bd1c5')
        poly([(5.2,2.2),(14.8,2.2),(14.8,3.9),(13.1,6.2),(6.9,6.2),(5.2,3.9)],'#d6a755')
        rect(x-9,y+17,20,6,blue)
        rect(x-15,y+14.5,6,11,ink)
    else:
        rect(x+48,y+40,24,16,'#8bd1c5')
        poly([(25.2,17.8),(34.8,17.8),(34.8,16.1),(33.1,13.8),(26.9,13.8),(25.2,16.1)],'#d6a755')
        rect(x+57,y+29,6,20,blue)
        rect(x+54.5,y+49,11,6,ink)
txt(0,316,'PCB160    /    R01 M8     •     ОСИ X И Y',teal,14,True)
txt(0,298,'Рельсы на широких гранях профиля 20 × 40',ink,24,True)
txt(0,278,'X   •   2 × 388 мм',teal,15,True)
txt(258,278,'Y   •   2 × 300 мм',teal,15,True)
for y in [96,176]:section(46,y,True)
rect(86,96,16,160,'#708da1')
rect(46,76,80,20,'#9cc8bc')
rect(102,96,24,160,'#9cc8bc')
dim(18,116,18,196,'40')
dim(46,265,86,265,'20')
dim(137,96,137,176,'40')
txt(151,252,'Вид с торца',blue,12,True)
for k,t in enumerate(['Профили стоят друг на друге.','Рельсы в нижних пазах.','От нижнего края до оси 10 мм.','Оси по Z — 202 и 242 мм.','','Задняя пластина 388 × 80 × 8.','Щека опоры 40 × 80 × 12.','Подошва 40 × 40 × 10.']):txt(151,235-k*14,t,ink,10)
section(287,178,False)
rect(287,138,80,40,'#9cc8bc')
rect(276,125,102,13,'#738998')
dim(287,249,367,249,'40')
dim(347,239,367,239,'10')
dim(277,178,277,218,'20')
dim(277,138,277,178,'20')
txt(385,252,'Правая опора Y',blue,12,True)
for k,t in enumerate(['Слева — зеркально.','Рельс в наружном пазу.','Оси профилей X = ±62 мм.','Оси рельсов X = ±72 мм.','','Сплошная подкладка','40 × 20 × 280 мм.','Верх профиля Z = 56 мм.','Верх стола Z = 81 мм.']):txt(385,235-k*14,t,ink,10)
txt(260,101,'Рельсы MGN12 · винты М3×10 в пазовые гайки',teal,12,True)
txt(260,86,'Профиль с открытым пазом 6. Сечения упрощены.',blue,11)
ax.plot([0,495],[66,66],lw=.8,color='#bfd1d7')
txt(0,53,'Углубления под головки   /   Ø × глубина, мм',orange,13,True)
txt(0,37,'На рельсах Ø6 × 3,5 по модели. На пластине сзади Ø10,5 × 4 под низкую головку. На щеках сзади Ø9,5 × 6.',ink,11)
txt(0,23,'Подошвы X — Ø11,5 × 6,4 сверху под М6 и Ø9,5 × 5,5 снизу под М5. Установить подошвы до установки балки.',ink,11)
txt(0,9,'До сверления проверить реальное сечение, головки и гайки. Размеры отверстий рельса сверять с паспортом изготовителя.',blue,10)
fig.savefig(O/'XY_2040.png',dpi=150)
