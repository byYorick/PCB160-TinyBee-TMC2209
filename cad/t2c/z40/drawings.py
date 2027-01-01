"""Drilling maps, nominal orthographic dimensions and pitch. Not toolpaths."""
from pathlib import Path
import math,csv
import ezdxf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,Rectangle,Circle,Polygon
from collections import Counter
O=Path(__file__).resolve().parent/'out'
(O/'DXF').mkdir(exist_ok=True)
holes=list(csv.reader((O/'holes.csv').open(encoding='utf-8-sig'),delimiter=';'))[1:]
# tabulated plate origins are the lower left of the unrounded blank, in the indicated plane.
maps=[('A01','y',-50,172,100,100,0),('A03','y',-50,172,100,100,0),('A09','z',-40,34,80,50,0),
      ('A10','y',-40,120,80,50,0),('A11','y',-40,274,80,50,0),
      ('A02L','y',-45,126,26,214,0),('A02R','y',19,126,26,214,0),('A08','z',-18,44,36,31,0)]
navy='#163941';teal='#08766f';orange='#ca571a';blue='#30679e'
def sheet(name,axis,u0,v0,W,D,R):
    doc=ezdxf.new('R2010');doc.units=4;m=doc.modelspace()
    for layer,col in [('OUTLINE',7),('TAP_NOMINAL',5),('THROUGH',3),('BORE_MINUS',1),('BORE_PLUS',30),('POCKET_PLUS',2)]:
        doc.layers.add(layer,color=col)
    B=math.tan(math.pi/8)
    poly=[(0,R,0),(0,D-R,-B),(R,D,0),(W-R,D,-B),(W,D-R,0),(W,R,-B),(W-R,0,0),(R,0,-B)] if R else [(0,0,0),(W,0,0),(W,D,0),(0,D,0)]
    m.add_lwpolyline(poly,format='xyb',close=True,dxfattribs={'layer':'OUTLINE'})
    for part,ax,x,v,lo,hi,d,kind,a,e,c in holes:
        if part!=name or ax!=axis:continue
        pos=(float(x)-u0,float(v)-v0)
        layer='TAP_NOMINAL' if 'tap' in kind else 'POCKET_PLUS' if 'pocket' in kind else 'THROUGH'
        m.add_circle(pos,float(d)/2,dxfattribs={'layer':layer})
        if c:
            side='MINUS' if float(a)<=float(lo) else 'PLUS'
            m.add_circle(pos,float(c)/2,dxfattribs={'layer':'BORE_'+side})
    path=O/'DXF'/(name+'.dxf')
    doc.saveas(path)
    read=ezdxf.readfile(path)
    assert not read.audit().has_errors
    print(name,len(read.modelspace().query('CIRCLE')),'circles',axis,'origin',u0,v0)
for spec in maps:sheet(*spec)
fig=plt.figure(figsize=(14,9),facecolor='white')
fig.text(.04,.946,'PCB160    /    R01 M8      •      Z40',fontsize=14,color=teal,weight='bold')
fig.text(.04,.89,'Привод и размерная цепь оси Z',fontsize=25,weight='bold',color=navy)
ax=fig.add_axes([.02,.085,.5,.77]); ax.set_aspect('equal'); ax.axis('off');ax.set_xlim(-151,174);ax.set_ylim(84,427)
def box(x1,y1,x2,y2,c,edge=navy,r=1.1):
    ax.add_patch(FancyBboxPatch((x1,y1),x2-x1,y2-y1,boxstyle=f'round,pad=0,rounding_size={r}',fc=c,ec=edge,lw=.9))
def txt(x,y,s,c=navy,sz=10,**kw):ax.text(x,y,s,ha='center',va='center',color=c,fontsize=sz,**kw)
def note(x,z,y,label,l):
    edge=-72 if l else 71
    ax.plot([x,edge*.87,edge],[z,y,y],c=teal,lw=1)
    ax.scatter([x],[z],s=15,color=teal,zorder=6)
    ax.text(edge+(-3 if l else 3),y,label,fontsize=10,color=navy,va='center',ha='right' if l else 'left')
def dim(x1,x2,y,z,lab):
    for x in [x1,x2]:ax.plot([x,x],[z,y],lw=.7,c=teal)
    ax.annotate('',(x1,y),(x2,y),arrowprops=dict(arrowstyle='<->',color=teal,lw=1.1,shrinkA=0,shrinkB=0))
    txt((x1+x2)/2,y-6,lab,teal,10,weight='bold')
box(-50,172,50,272,'#e1ebeb',r=0)
box(-40,120,40,170,'#c7d6db',r=0)
box(-40,274,40,324,'#c7d6db',r=0)
for s in (-32,32):
    box(s-13,126,s+13,340,'#99adb9')
    box(s-6,134.5,s+6,309.5,'#fbfcfc')
    for h in range(147,298,25):ax.add_patch(Circle((s,h),2.6,fc=navy))
    for h in (196,248):
        box(s-13.5,h-22.7,s+13.5,h+22.7,'#307296')
        for q in (-20,20):box(s-13,h+q-1,s+13,h+q+1,'#e17240',r=0)
        for x in (-10,10):
            for v in (-10,10):ax.add_patch(Circle((x+s,h+v),1.5,fc='white'))
box(-4,157,4,287,'#bac9d0')
for i in range(159,286,2):ax.plot([-4,4],[i,i+1],lw=.45,c=navy)
for h in [179,265]:box(-16,h-5,16,h+5,teal)
box(-15,208,15,236,'#eda944',r=2)
for x in (-10,10):
    for h in (214,230):ax.add_patch(Circle((x,h),2,fc=navy))
for h in (163,281):ax.add_patch(Circle((10,h),2.5,fc=orange))
box(-18,285,18,305,'#79939e')
box(-5,305,5,312,'#eda944')
box(-9.5,312,9.5,337,teal)
box(-2.5,337,2.5,346,'#79939e')
box(-40,340,40,348,'#c7d6db')
box(-21.15,348,21.15,388,navy)
box(-20,388,20,412,'#36545e')
txt(0,369,'NEMA 17','white',9,weight='bold')
dim(-32,32,103,127,'64 мм')
for x,h,y,t,l in [(-14,399,401,'Тормоз',True),(-34,344,360,'A09  Фланец',True),(-6,322,329,'Муфта 5 × 5',True),(-13,295,301,'A07 + A08',True),(-32,248,255,'MGN12H × 4',True),(-12,222,215,'N01  Гайка',True),(-10,179,161,'Нижний упор',True),(8,315,323,'A11  Верх',False),(48,251,250,'A01  Плита X',False),(10,281,300,'Верхний датчик',False),(12,265,280,'Верхний упор',False),(32,222,226,'MGN12 × 175',False),(1,196,190,'Винт Tr8×2',False),(10,163,154,'Нижний датчик',False),(42,138,133,'A02  Проставка',False),(7,124,111,'A10  Низ',False)]:note(x,h,y,t,l)
fig.text(.525,.804,'От балки к фрезе  /  вид сверху',fontsize=15,weight='bold',color=navy)
ax=fig.add_axes([.51,.382,.469,.404]);ax.set_aspect('equal');ax.axis('off');ax.set_xlim(-65,176);ax.set_ylim(-39,109)
box(-57,98,57,106,'#afc4ce')
for s in (-32,32):
    box(s-22.7,85,s+22.7,98,blue)
    box(s-13,56,s+13,75,'#97aebb')
    box(s-6,48,s+6,56,'white')
    box(s-13.5,43,s+13.5,48,blue)
box(-50,75,50,85,'#d7e4ea')
box(-50,31,50,43,'#cfdde2')
box(-46,.5,46,31,'#70a39d')
box(-46,-34,46,-.5,teal)
ax.add_patch(Circle((0,0),26,fc='white',ec=navy,lw=1.5))
ax.add_patch(Circle((0,59),4,fc='#eda944',ec=navy))
txt(0,0,'Ø52',sz=12,weight='bold')
for x,y,t in [(57,98,'Y 98   Грань балки'),(50,85,'Y 85   Каретки X'),(50,75,'Y 75   Задняя плита'),(45,56,'Y 56   Проставки'),(50,43,'Y 43   Каретки Z'),(50,31,'Y 31   Плита A03'),(26,0,'Y 0     Ось фрезы')]:
    ax.plot([x,65],[y,y],color=teal,lw=.85)
    ax.text(68,y,t,color=navy,va='center',fontsize=10)
fig.text(.525,.343,'13 + 10 + 19 + 13 + 12 + 31 = 98 мм',color=teal,weight='bold',fontsize=15)
fig.text(.525,.274,'Положение инструмента',color=navy,weight='bold',fontsize=15)
for i,t in enumerate(['q = 0 в середине хода. Положительное направление вверх.','Программный ход ±20 мм   /   упоры ±24 мм','При вылете 16 мм касание меди на q = −13,4 мм.','Перемещения по X и Y с опущенной фрезой только в поле ±80 мм.']):
    fig.text(.525,.224-.042*i,t,color=navy,fontsize=10.4)
fig.text(.04,.038,'Принципиальная схема, размеры в мм. Зоны крепления уточнить по деталям. Слева передняя плита и шпиндель сняты.',fontsize=10,color='#547179')
fig.savefig(O/'dimensions.png',dpi=155);fig.savefig(O/'dimensions.svg')

# Stock blank sheet, in a single scale. Front view of A01/A03/A10/A11, top view of A09.
fig=plt.figure(figsize=(12,9.3),facecolor='white')
ax=fig.add_axes([.02,.08,.96,.80]);ax.set_aspect('equal');ax.axis('off')
ax.set_xlim(-97,244);ax.set_ylim(103,337)
fig.text(.042,.94,'PCB160    /    R01 M8     •     ОСЬ Z',color=teal,fontsize=14,weight='bold')
fig.text(.042,.885,'Пять пластин из двух форматов заготовок',color=navy,fontsize=23,weight='bold')
def plate(n,x0,y0,fill):
    _,axis,u,v,w,h,_=next(t for t in maps if t[0]==n)
    ax.add_patch(Rectangle((x0,y0),w,h,lw=1.5,edgecolor=navy,facecolor=fill))
    for part,axh,X,V,l,r,d,k,a,e,c in holes:
        if part!=n or axh!=axis: continue
        x,y=x0+float(X)-u,y0+float(V)-v
        radius=float(d)/2
        if c:
            color=orange if float(a)>float(l) else teal
            ax.add_patch(Circle((x,y),float(c)/2,ec=color,fc='white',lw=1))
        color=blue if 'tap' in k else orange if 'pocket' in k else navy
        ax.add_patch(Circle((x,y),radius,ec=color,fc=color if 'tap' in k else 'white',lw=1))
def tag(x,y,code,desc,stock,side):
    ha='right' if side=='L' else 'left'
    for z,text,c,sz,wt in [(7,code,teal,14,'bold'),(0,desc,navy,11,'normal'),(-7,stock,navy,11,'bold')]:
        ax.text(x,y+z,text,ha=ha,va='center',color=c,fontsize=sz,weight=wt)
for n,y,desc in [('A11',274,'Верхняя связь'),('A01',172,'Плита X'),('A10',120,'Нижняя связь')]:
    plate(n,-50 if n=='A01' else -40,y,'#e8f5f2' if n=='A01' else '#ecf1f6')
    tag(-60,y+(50 if n=='A01' else 25),n,desc,'100 × 100 × 10' if n=='A01' else '80 × 50 × 10','L')
for x in (-32,32):
    ax.plot([x,x],[126,328],lw=.85,ls='--',c=teal,alpha=.72)
for cx in (-32,32):
    for cz in (202,242):
        ax.add_patch(Rectangle((cx-22.7,cz-13.5),45.4,27,ls='--',lw=.8,edgecolor=orange,facecolor='none'))
ax.annotate('Зазор 0,7 мм',xy=(13.5,293),xytext=(13.5,312),ha='center',color=orange,fontsize=9,arrowprops=dict(arrowstyle='->',color=orange,lw=.9))
txt(142,117,'Оранжевый пунктир — каретки X.',orange,11)
txt(142,109,'Выступ за край A01 по 4,7 мм. Проверить опору.',orange,10)
dim(-32,32,113,120,'64')
for gap in (171,273):
    ax.plot([36,46,51],[gap,gap,gap+4],color=orange,lw=1)
    ax.text(52,gap+4,'2 мм',color=orange,fontsize=10,va='center')
plate('A03',79,224,'#e8f5f2')
tag(185,274,'A03','Плита шпинделя','100 × 100 × 12','R')
plate('A09',89,146,'#ecf1f6')
tag(185,171,'A09','Фланец мотора','80 × 50 × 8','R')
txt(129,213,'Вид спереди',teal,11)
txt(129,135,'Вид сверху',teal,11)
txt(0,332,'Задние пластины · вид спереди',teal,11,weight='bold')
fig.text(.045,.054,'Размеры в мм. Пунктиром показаны оси цельных проставок A02. Синим отмечены резьбовые отверстия.',fontsize=11,color=navy)
fig.text(.045,.025,'Цековки со стороны меньшей координаты выделены бирюзовым, с обратной стороны — оранжевым. Глубины в plate_holes.csv.',fontsize=10,color='#547179')
fig.savefig(O/'stock.png',dpi=155);fig.savefig(O/'stock.svg')
# Nominal layout in the same orientation as the DXFs. Never use tap diameters as drill sizes.
with (O/'plate_holes.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';',lineterminator='\n')
    w.writerow(['Деталь','Вид','X от левого края, мм','От нижнего края, мм','Назначение','Ø CAD или номинал резьбы','Глубина, мм','Сторона выборки','Ø цековки','Глубина цековки'])
    for name,axis,u0,v0,W,D,R in maps[:5]:
        circles=[];gaps=[]
        for part,ax,x,v,lo,hi,d,kind,a,e,c in holes:
            if part!=name:continue
            assert ax==axis
            x,v=float(x)-u0,float(v)-v0
            r=float(c or d)/2
            gaps.extend([x-r,v-r,W-x-r,D-v-r])
            gaps.extend(math.hypot(x-X,v-V)-r-r0 for X,V,r0 in circles)
            circles.append((x,v,r))
            side=''
            if c:side=('спереди' if float(a)<=float(lo) else 'сзади') if axis=='y' else ('снизу' if float(a)<=float(lo) else 'сверху')
            if 'pocket' in kind:side='сзади'
            w.writerow([part,'спереди' if axis=='y' else 'сверху',x,v,kind,d,round(float(hi)-float(lo),3),side,c,round(float(e)-float(a),3) if c else ''])
        assert min(gaps)>0,(name,min(gaps))
        print(name,len(circles),'centres, minimum nominal web to edge or between projected holes, mm',round(min(gaps),3))
