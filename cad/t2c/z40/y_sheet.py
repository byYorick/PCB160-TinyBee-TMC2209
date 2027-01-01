"""Dimensioned assembly sections. Coordinates match Y_Drive.step, mm."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
O=Path(__file__).parent/'out'
ink='#153943';line='#5c7883';teal='#08766f';blue='#5383a2';amber='#c66024';gold='#ffbf5d';grey='#dfeaec';metal='#adbec9'
fig=plt.figure(figsize=(15,10.6),facecolor='white')
def title(x,y,t,k=14,c=ink):
    fig.text(x,y,t,fontsize=k,color=c,weight='bold' if k>=14 else 'normal')
def panel(pos,lim):
    global ax
    ax=fig.add_axes(pos);ax.axis('off');ax.set_aspect('equal')
    ax.set_xlim(lim[:2]);ax.set_ylim(lim[2:])
def box(x,y,w,h,c,ec=ink,lw=.85):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw))
def txt(x,y,t,c=ink,k=11):ax.text(x,y,t,color=c,fontsize=k,ha='center',va='center')
def dim(x1,x2,y,t,off=4):
    ax.annotate('',(x1,y),(x2,y),arrowprops=dict(arrowstyle='<->',color=teal,shrinkA=0,shrinkB=0))
    txt((x1+x2)/2,y+off,t,teal)
def segment(x,y,x2,y2,c=line):
    ax.plot([x,x2],[y,y2],ls='--',lw=.8,color=c)
title(.04,.945,'PCB160    /    R01 M8      •      ПРИВОД СТОЛА',14,teal)
title(.04,.891,'Нижняя ось Y    /    Tr8×2',26)
title(.04,.849,'Вид справа   ·   Передний край слева   ·   Нуль Y в центре основания   ·   Размеры в мм',12,line)
panel([.025,.543,.95,.297],[-178,253,-1,96])
box(-140,6,280,10,'#b1d9d4')
box(-105,69,210,12,grey)
txt(0,75,'Стол 215 × 210 × 12',ink,12)
segment(-155,69,239,69)
box(-136,16,20,45,metal);box(-140,30,4,26,teal)
box(108,16,25,45,metal);box(133,30,4,26,teal)
box(183,16,8,50,teal);box(191,21.85,48,42.3,ink)
txt(215,43,'NEMA 17','white',11)
box(-137,40,12,6,blue);box(-125,39,244,8,blue)
box(119,40,23,6,blue);box(142,40.5,21,5,blue);box(166,40.5,25,5,blue)
box(152,33.5,25,19,teal)
for x in [-100,80]:box(x,33,20,36,'none',amber,1.3)
box(-10,33,20,36,gold);txt(0,61,'М4')
for x in [-90,0,90]:segment(x,26,x,84)
txt(-90,88,'−90',amber);txt(90,88,'+90',amber);txt(0,88,'0')
txt(-108,56,'16',amber);txt(104,56,'8',amber)
txt(-126,65,'606ZZ',ink,10);txt(120,65,'706C × 2',ink,10)
txt(164.5,57,'5 × 5',teal,10)
txt(-54,56,'Гайка 46 × 20 × 36')
txt(44,30,'Ось Z = 43',blue)
txt(-58,11,'Основание PETG   ·   верх Z = 16',teal)
for x in (-137,163):segment(x,39,x,2)
dim(-137,163,2,'300',9)
title(.04,.508,'Передняя опора',16,teal)
title(.357,.508,'Задняя опора',16,teal)
title(.68,.508,'Фланец мотора',16,teal)
def face(x,w,anchor,back):
    panel([x,.253,.277,.239],[-46,46,-7,57])
    box(-w/2,0,w,45,grey)
    for sign in (-1,1):
        a=sign*anchor
        box(a-2.75,0,5.5,37,'white',line)
        box(a-4.75,37,9.5,8,'white',line)
        segment(a,-3,a,50)
    for r,col in ((8.5,metal),(6.5,'white'),(3,blue)):
        ax.add_patch(Circle((0,27),r,fc=col,ec=ink,lw=1))
    for a in [-9,9]:
        for z in [20.5,33.5]:ax.add_patch(Circle((a,z),1.5,fc=teal))
    if back:
        for a in [-34,34]:
            for z in [14,34]:ax.add_patch(Circle((a,z),2.5,fc=amber))
    segment(-45,27,45,27)
    dim(-anchor,anchor,-3,str(anchor*2),-3)
    txt(0,52,'80 × 25 × 45' if back else '50 × 20 × 45',ink,12)
face(.038,50,18,False);face(.354,80,26,True)
panel([.676,.253,.277,.239],[-46,46,-7,57])
box(-40,0,80,50,grey)
for x in [-34,34]:
    for z in [14,34]:
        for r,c in [(4.75,amber),(2.75,'white')]:ax.add_patch(Circle((x,z),r,fc=c,ec=ink,lw=.65))
for x in [-15.5,15.5]:
    for z in [11.5,42.5]:
        for r,c in [(3.1,teal),(1.75,'white')]:ax.add_patch(Circle((x,z),r,fc=c,ec=ink,lw=.65))
ax.add_patch(Circle((0,27),11.5,fc='white',ec=ink))
txt(0,27,'Ø23')
dim(-15.5,15.5,-3,'31',-3)
for left,lines in [(.04,['Два М5×90 при X = ±18, Y = −128.','Подшипник 606ZZ, посадка Ø17 × 6.','Торец вала закрыт крышкой.','Осевой зазор до крышки 1.']),(.357,['Два М5×90 при X = ±26, Y = +115.','Пара 706C по схеме DB, Ø17 × 12.','Четыре М5 в торце под проставки.','Ось на 27 выше низа опоры.']),(.68,['Заготовка 80 × 50 × 8, ось на высоте 27.','Мотор на четырёх М3×8, сетка 31 × 31.','Четыре М5×65 через проставки 50.','Зазор под столом 3.'])]:
    for i,t in enumerate(lines):title(left,.214-i*.033,t,11)
title(.04,.064,'Оранжевые контуры показывают крайние положения гайки. Рабочее поле для фрезерования ограничено ±80 мм.',12,amber)
title(.04,.03,'Эскиз для примерки. Виды отверстий и глубины указаны в Y_Drill.csv и STEP. Проверить посадки по фактическим деталям.',11,line)
fig.savefig(O/'Y_layout.png',dpi=150)
