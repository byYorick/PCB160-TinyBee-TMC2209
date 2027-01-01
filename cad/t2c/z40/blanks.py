"""Audit stock envelopes from the actual CAD export. All measurements in mm."""
import csv, re
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parent
O=D/'out'
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=';'))
parts={r['name']:r for r in read(O/'parts.csv')}
def dims(n):return tuple(float(parts[n][k]) for k in 'XYZ')
al='Al 6082-T6'
# Stock is given in purchase order, not necessarily assembly XYZ. Round bar uses bounding square.
groups=[
('A01 A12',al,(100,100,10),'Плита','Каретки X, упоры, проставки'),
('A03',al,(100,100,12),'Плита','Каретки Z, гайка и хомут'),
('XN','Бронза антифрикционная',(30,40,30),'Полоса','30×38×24, Tr8×2 по X и четыре М4 с передней стороны'),
('A09',al,(80,50,8),'Плита','Цековки М3 снизу, М4 сверху'),
('A02L A02R',al,(30,20,220),'Полоса','Торцевать до 214. Проверить обе опорные поверхности в паре'),
('A04_179 A04_265',al,(30,10,35),'Полоса','Торцевать до 30, проход Ø12, две резьбы M4'),
('A05 A06',al,(60,30,100),'Полоса','До 92×60×29,5 каждую. Общая расточка Ø52 с прокладкой 1'),
('A07',al,(30,16,35),'Полоса','Торцевать до 30. Расточить под парные подшипники'),
('A08',al,(30,4,35),'Полоса','Торцевать до 30, отверстия под вал и винты'),
('N01','Бронза антифрикционная',(30,30,35),'Квадрат','Торцевать до 28, нарезать Tr8×2 и четыре М4'),
('TR8x2','Сталь для винта',(10,10,200),'Круг','V01. Точить Tr8×2 с заплечиком и шейками под опору и муфту'),
('spacer1 spacer2','Сталь',(10,10,50),'Круг','B02 и B03 из одного отрезка. Точить Ø9/6 длиной 2 и 4,5'),
]
def fmt(t):return '×'.join(f'{v:g}' for v in t).replace('.',',')
seen=set()
with (O/'blanks.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';',lineterminator='\n')
    w.writerow(['Детали STEP','Материал','Вид','Заготовка, мм','Заготовок, шт.','Готовый габарит XYZ, мм','Операции и назначение'])
    for keys,material,b,typ,note in groups:
        names=keys.split()
        for n in names:
            assert n not in seen and all(x<=y for x,y in zip(sorted(dims(n)),sorted(b))),n
            seen.add(n)
        w.writerow([keys,material,typ,fmt(b) if typ!='Круг' else 'Ø'+fmt(b[1:]),len(names) if typ!='Круг' else 1,' / '.join(dict.fromkeys(fmt(dims(n)) for n in names)),note])
assert seen=={n for n,p in parts.items() if p['custom']=='1'}|{'spacer1','spacer2'}
print('15 custom parts and two bearing spacers covered by nominal stock.')
with (O/'holes.csv').open(encoding='utf-8-sig') as f:holes=list(csv.reader(f,delimiter=';'))[1:]
def rail_bar(key,x0):
    a=[]
    for p,ax,x,v,start,end,d,k,cs,ce,cd in holes:
        if p!=key:continue
        x=float(x)-x0
        z=float(v)-126 if ax=='y' else ''
        y=float(v)-55 if ax=='z' else ''
        side='Верх' if ax=='z' else ('Тыл' if k=='M4 tap' else 'Под рельсом')
        depth=float(end)-float(start)
        desc='М'+d if 'tap' in k else 'Ø3,4 сквозное, цековка Ø6 на 3,2'
        if cd:assert min(x,30-x)-float(cd)/2>=2.5
        a.append([side,x,y,z,desc,depth])
    return a
rows=rail_bar('A02L',-47)
assert rows==rail_bar('A02R',17) and len(rows)==21
assert [r[3] for r in rows if r[4]=='М3']==list(range(21,172,25))
assert [r[2] for r in rows if r[0]=='Верх']==[5,15]
with (O/'A02.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';',lineterminator='\n')
    w.writerow(['Сторона','X от левой грани','Y от плоскости рельса','Z от низа','Тип','Глубина CAD, мм'])
    w.writerows(rows)
print('A02L/R identical local hole patterns, 21 positions each. Edge at counterbore 2.5 mm.')
cad=Counter(m[1].replace('x','×') for n in parts if (m:=re.search(r'_(M[345]x\d+)_',n)))
bom=Counter()
for r in read(D/'BOM.csv'):
    if r['Код'].startswith('F'):bom[r['Позиция'].split()[-1]]+=int(r['Количество'])
assert cad==bom,(cad,bom)
print('All',sum(cad.values()),'fasteners agree with BOM:',dict(sorted(cad.items())))

# Positions below use the same local datum as A02.csv. Project the rear holes through the bar.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
ink='#163941';teal='#08766f';blue='#30679e';orange='#bf501a'
fig=plt.figure(figsize=(12,7),facecolor='white')
ax=fig.add_axes([.02,.04,.96,.9])
ax.set_aspect('equal');ax.set_xlim(-10,300);ax.set_ylim(-25,144);ax.axis('off')
def label(x,y,t,col=ink,size=11,bold=False,align='left'):
    ax.text(x,y,t,color=col,fontsize=size,weight='bold' if bold else 'normal',ha=align,va='center')
def edge(x1,x2,y,t):
    ax.annotate('',(x1,y),(x2,y),arrowprops=dict(arrowstyle='<->',color=teal,shrinkA=0,shrinkB=0))
    ax.text((x1+x2)/2,y,t,color=teal,fontsize=10,weight='bold',ha='center',va='center',bbox=dict(fc='white',ec='none',pad=2))
def rect(x,y,w,h):
    ax.add_patch(Rectangle((x,y),w,h,facecolor='#ecf4f4',edgecolor=ink,lw=1.5))
def dot(x,y,r,color,fill='white'):
    ax.add_patch(Circle((x,y),r,facecolor=fill,edgecolor=color,lw=1.45))
label(0,139,'PCB160    /    Z40      •      A02 L + R',teal,14,True)
label(0,125,'Проставки рельсов из полосы 30 × 20 мм',ink,22,True)
label(0,113,'Две одинаковые детали. Длина после торцевания 214 мм. Все размеры в мм.',ink,12)
label(0,100,'Вид со стороны рельса    ·    7 резьб М3 и 8 отверстий под винты М3',teal,12,True)
rect(0,59,214,30)
edge(0,214,53,'214')
ax.plot([0,214],[74,74],ls='--',color=teal,lw=.7)
label(0,45,'Отверстия с тыла    ·    4 резьбы M4 в проекции на тот же вид',orange,12,True)
rect(0,6,214,30)
ax.plot([0,214],[21,21],ls='--',color=orange,lw=.7)
label(243,100,'Верхний торец',teal,12,True)
rect(247,64,45,30)
label(269.5,58,'Сторона рельса',teal,9,False,'center')
label(269.5,48,'2 резьбы M4',ink,11,True,'center')
label(269.5,40,'X = 15',ink,10,False,'center')
label(269.5,33,'Y = 5 и 15',ink,10,False,'center')
for side,x,y,z,k,d in rows:
    if side=='Верх':dot(247+1.5*x,64+1.5*y,3,blue,blue)
    elif side=='Тыл':
        dot(z,6+x,2,orange,orange)
        label(z,13,str(int(z)),orange,10,True,'center')
    elif k=='М3':
        dot(z,59+x,1.5,blue,blue)
        label(z,79,str(int(z)),blue,9,True,'center')
    else:
        dot(z,59+x,3,teal)
        dot(z,59+x,1.7,ink)
        if x<10:label(z,93,str(int(z)),teal,9,True,'center')
for y in [74,21]:
    label(-2,y,'0',ink,10,False,'right')
    label(217,y,'Z →',ink,11,True)
label(0,-4,'На обоих длинных видах нижний торец детали слева. X направлен вниз, Z вправо.',ink,11)
label(0,-13,'Отверстия Ø3,4 с цековками Ø6 глубиной 3,2 на X = 5,5 и 24,5. Резьбы по центру на X = 15.',ink,11)
label(0,-22,'Глубины и координаты приведены в A02.csv. Перед обработкой сверить базирование и реальный рельс.',teal,10)
fig.savefig(O/'A02.png',dpi=150)
