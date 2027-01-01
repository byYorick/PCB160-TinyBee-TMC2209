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
maps=[('A01','y',-55,120,110,204,3),('A03','y',-53,163,106,118,4),('A09','z',-43,32,86,52,4),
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
box(-55,120,55,324,'#e1ebeb',r=3)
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
for h in (151,293):ax.add_patch(Circle((49,h),2.5,fc=orange))
box(-18,285,18,305,'#79939e')
box(-5,305,5,312,'#eda944')
box(-9.5,312,9.5,337,teal)
box(-2.5,337,2.5,346,'#79939e')
box(-43,340,43,348,'#c7d6db')
box(-21.15,348,21.15,388,navy)
box(-20,388,20,412,'#36545e')
txt(0,369,'NEMA 17','white',9,weight='bold')
dim(-32,32,103,127,'64 мм')
for x,h,y,t,l in [(-14,399,401,'Тормоз',True),(-34,344,360,'A09  Опора',True),(-6,322,329,'Муфта 5 × 5',True),(-13,295,301,'A07 + A08',True),(-32,248,255,'MGN12H × 4',True),(-12,222,215,'N01  Гайка',True),(-10,179,161,'Нижний упор',True),(46,313,328,'A01  Плита X',False),(49,293,302,'Верхний датчик',False),(12,265,280,'Верхний упор',False),(32,222,226,'MGN12 × 175',False),(1,196,190,'Винт Tr8×2',False),(49,151,154,'Нижний датчик',False),(42,129,124,'A02  Проставка',False)]:note(x,h,y,t,l)
fig.text(.525,.804,'От балки к фрезе  /  вид сверху',fontsize=15,weight='bold',color=navy)
ax=fig.add_axes([.51,.382,.469,.404]);ax.set_aspect('equal');ax.axis('off');ax.set_xlim(-65,176);ax.set_ylim(-39,109)
box(-57,98,57,106,'#afc4ce')
for s in (-32,32):
    box(s-22.7,85,s+22.7,98,blue)
    box(s-13,56,s+13,75,'#97aebb')
    box(s-6,48,s+6,56,'white')
    box(s-13.5,43,s+13.5,48,blue)
box(-55,75,55,85,'#d7e4ea')
box(-53,31,53,43,'#cfdde2')
box(-46,.5,46,31,'#70a39d')
box(-46,-34,46,-.5,teal)
ax.add_patch(Circle((0,0),26,fc='white',ec=navy,lw=1.5))
ax.add_patch(Circle((0,59),4,fc='#eda944',ec=navy))
txt(0,0,'Ø52',sz=12,weight='bold')
for x,y,t in [(57,98,'Y 98   Грань балки'),(55,85,'Y 85   Каретки X'),(55,75,'Y 75   Задняя плита'),(45,56,'Y 56   Проставки'),(53,43,'Y 43   Каретки Z'),(53,31,'Y 31   Плита A03'),(26,0,'Y 0     Ось фрезы')]:
    ax.plot([x,65],[y,y],color=teal,lw=.85)
    ax.text(68,y,t,color=navy,va='center',fontsize=10)
fig.text(.525,.343,'13 + 10 + 19 + 13 + 12 + 31 = 98 мм',color=teal,weight='bold',fontsize=15)
fig.text(.525,.274,'Положение инструмента',color=navy,weight='bold',fontsize=15)
for i,t in enumerate(['q = 0 в середине хода. Положительное направление вверх.','Программный ход ±20 мм   /   упоры ±24 мм','При вылете 16 мм касание меди на q = −13,4 мм.','Перемещения по X и Y с опущенной фрезой только в поле ±80 мм.']):
    fig.text(.525,.224-.042*i,t,color=navy,fontsize=10.4)
fig.text(.04,.038,'Принципиальная схема, размеры в мм. Зоны крепления уточнить по деталям. Слева передняя плита и шпиндель сняты.',fontsize=10,color='#547179')
fig.savefig(O/'dimensions.png',dpi=155);fig.savefig(O/'dimensions.svg')
