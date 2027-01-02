"""Generate and read back 1:1 plate outlines and the Z40 solid purchasing lists."""
from pathlib import Path
import csv
from collections import Counter
import ezdxf
from plates import plates, FRONT, REAR, SHIFTS, taps
root=Path(__file__).resolve().parent
base=root.parent/'t2c/z40'
out=root/'out'
(out/'DXF').mkdir(exist_ok=True)
def write(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,delimiter=';',lineterminator='\n').writerows(rows)
def read(path):
    with (base/path).open(encoding='utf-8-sig') as f:return list(csv.reader(f,delimiter=';'))
centres=[['Деталь','Длина','Ширина','Толщина','X от левой грани','Y от нижней грани','Диаметр насквозь']]
for name,(w,h,t,z,y,holes) in plates.items():
    doc=ezdxf.new('R2010',units=ezdxf.units.MM)
    doc.layers.add('OUTLINE',color=7)
    model=doc.modelspace()
    model.add_lwpolyline([(0,0),(w,0),(w,h),(0,h)],close=True,dxfattribs={'layer':'OUTLINE'})
    for u,v,d in sorted(holes):
        assert min(u,w-u,v,h-v)>d/2
        layer='THRU_'+str(d).replace('.','_')
        if layer not in doc.layers:doc.layers.add(layer,color=4)
        model.add_circle((u,v),d/2,dxfattribs={'layer':layer})
        centres.append([name,w,h,t,u,v,d])
    dest=out/'DXF'/(name+'.dxf')
    doc.saveas(dest)
    data=ezdxf.readfile(dest)
    assert data.units==4 and not data.audit().has_errors
    assert {(c.dxf.center.x,c.dxf.center.y,2*c.dxf.radius) for c in data.modelspace().query('CIRCLE')}==set(holes)
write('Drill.csv',centres)
change={
'A01':['Плита кареток X','1','Al 100×100×10','Новая разметка ряда на 81 мм от низа. См. A01.dxf'],
'A12':['Верхняя плита кареток X','1','Al 100×100×10','Новая разметка ряда на 31 мм от низа. См. A12.dxf'],
'A02':['Квадрат алюминиевый сплошной','2','20×20×200','15 резьб на деталь. Торцы М5, спереди 7 М3, сзади 6 М4. См. A02.csv'],
'A09':['Фланец мотора','1','Al 80×50×8','7 сквозных отверстий, применить новый DXF'],
'F02':['Винт ISO 4762 M4×12','12','A01 и A12 к A02','Резьба М4×0,7 глубиной 10, запас 3,5'],
'F03':['Винт ISO 4762 M3×10','14','MGN12 к A02','Резьба М3×0,5 глубиной 10, запас 3,5'],
'F06':['Винт ISO 4762 M3×12','4','Мотор под A09','Заход в мотор 4, проверить паспорт'],
'F10':['Винт ISO 4762 M5×20','1','A09 слева','С шайбой 1 мм, заход 11. Без цепи взять два таких винта']}
bom=read('BOM.csv')
assert set(change)<={r[0] for r in bom}
rows=[[r[0]]+change.get(r[0],r[1:]) for r in bom]
rows.extend([
['A10','Нижняя стяжка','1','Al 80×20×6','Два сквозных Ø5,5'],
['F10R','Винт ISO 4762 M5×30','1','A09 справа через 03_Arm','С шайбой и втулкой, заход 11'],
['F13','Винт ISO 4762 M5×16','2','Снизу через A10','Шайба 1 мм, заход 9'],
['F18','Плоская шайба M5','4','Ø10×1, отверстие 5,3','Проверить плоскость опоры'],
['F17','Втулка под М5','1','Al Ø8×10, отверстие 5,3','Правая опора печатного кронштейна'],
['C03','Кронштейн','1','PETG 03_Arm','При установке цепи']])
assert len({r[0] for r in rows})==len(rows)
write('BOM_Z40.csv',rows)
basebuy=read('out/Buy_screws.csv')
buy=Counter({(r[0],r[1]):int(r[2]) for r in basebuy[1:]})
notes={(r[0],r[1]):r[3] for r in basebuy[1:]}
for size,delta in {'M3×10':14,'M3×12':-10,'M3×8':-4,'M4×16':-12,'M4×12':12,'M5×20':1,'M5×30':1,'M4×14':4,'M3×6':4}.items():
    buy['ISO 4762',size]+=delta
assert sum(buy.values())==299 and min(buy.values())>0
write('Screws_XYZ_chain.csv',[basebuy[0]]+[[*k,count,notes.get(k,'')] for k,count in sorted(buy.items())])
print('4 DXF readbacks,',len(centres)-1,'holes,',sum(buy.values()),'screws XYZ and chain')
# Physical print size is A4. Plate and measurement coordinates are in millimetres.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
     '<rect width="210" height="297" fill="white"/>']
ink='#183440'
teal='#087572'
def label(x,y,s,size=3.5,bold=False,color=ink):
    svg.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}">{s}</text>')
def line(x,y,u,v,t=.16,c=ink):
    svg.append(f'<path d="M{x} {y} L{u} {v}" stroke="{c}" stroke-width="{t}"/>')
label(16,18,'PCB160    /    R01 M8     •     Z40     /     20 × 20 × 200',3.6,True,teal)
label(16,32,'Шаблон сверления',8,True)
label(16,41,'А4   •   1:1   •   Все размеры в мм   •   Вид сверху   •   Отверстия сквозные')
for name,base_y in [('A09',119),('A10',179)]:
    w,h,t,z,y,holes=plates[name]
    label(16,base_y-h-8,f'{name}    /    {w} × {h} × {t}',4.8,True,teal)
    svg.append(f'<rect x="16" y="{base_y-h}" width="{w}" height="{h}" fill="none" stroke="{ink}" stroke-width=".2"/>')
    for u,v,d in holes:
        x=16+u
        cy=base_y-v
        svg.append(f'<circle cx="{x}" cy="{cy}" r="{d/2}" stroke="{ink}" stroke-width=".17" fill="none"/>')
        for dx,dy in [(d/2+1,0),(0,d/2+1)]:line(x-dx,cy-dy,x+dx,cy+dy,.12,teal)
    label(16,base_y+6,'0,0   •   передний левый угол',3.1,True,teal)
    label(112,base_y-h-8,'Координаты центров  X / Y',4,True)
    for i,(u,v,d) in enumerate(sorted(holes)):
        label(112,base_y-h+4+i*7,f'{u:g}   /   {v:g}'.replace('.',','))
        label(166,base_y-h+4+i*7,f'Ø {d:g}'.replace('.',','),3.5,True)
line(16,195,194,195,.4,teal)
label(16,208,'Перед сверлением',5,True)
for i,s in enumerate(['Печатать в масштабе 100 % без подгонки к странице.',
    'Проверить отрезок 100 мм и высоту контура A09 по линейке.',
    'Сверить межосевое расстояние 64 мм и фланец двигателя 31 × 31 мм.',
    'Сначала накернить центры. Диаметр под буртик проверить на моторе.',
    'Для точного переноса использовать координаты или DXF.']):
    label(16,219+i*7,s)
line(16,269,116,269,.3)
for i in range(11):line(16+i*10,266,16+i*10,272,.22)
label(126,270,'100 мм',4,True,teal)
svg.append('</svg>')
(out/'Z40_A4.svg').write_text('\n'.join(svg)+'\n')

# Remap both the through circle and its rear counterbore on each plate.
rows=read('out/plate_holes.csv')
rear=[rows[0]]
for name,z0 in [('A01',130),('A12',232)]:
    doc=ezdxf.readfile(base/'out/DXF'/(name+'.dxf'))
    count=0
    for bit in doc.modelspace().query('CIRCLE'):
        p=bit.dxf.center
        if p.x in (18,82) and p.y+z0 in SHIFTS:
            bit.dxf.center=(p.x,SHIFTS[p.y+z0]-z0)
            count+=1
    assert count==4
    dest=out/'DXF'/(name+'.dxf')
    doc.saveas(dest)
    doc=ezdxf.readfile(dest)
    assert doc.units==4 and not doc.audit().has_errors
    circles={(c.dxf.center.x,c.dxf.center.y,round(c.dxf.radius*2,3)) for c in doc.modelspace().query('CIRCLE')}
    for r in rows:
        if r[0]!=name:continue
        x,h=map(float,r[2:4])
        if r[4]=='tie M4':
            h=SHIFTS.get(h+z0,h+z0)-z0
            r[3]=str(h)
            assert h+z0-140 in REAR
        assert (x,h,float(r[5])) in circles
        if r[8]:assert (x,h,float(r[8])) in circles
        rear.append(r)
write('Rear_plates.csv',rear)
bar=[['Грань','X от края','От низа или центр торца','Резьба','Сверло Ø для нарезного метчика','Глубина резьбы по CAD']]
for (x,y,z),axis,d,h in taps(0):
    face={1:'Спереди',-1:'Сзади'}.get(axis[1],'Низ' if axis[2]==1 else 'Верх')
    bar.append([face,10,z-140 if axis[1] else 10,'M'+str(d),{3:2.5,4:3.3,5:4.2}[d],h])
assert len(bar)==16
write('A02.csv',bar)
for side,centres,drill in [('front',FRONT,2.5),('rear',REAR,3.3)]:
    doc=ezdxf.new('R2010',units=ezdxf.units.MM)
    doc.layers.add('OUTLINE',color=7)
    doc.layers.add('PILOT_BLIND',color=4)
    m=doc.modelspace()
    m.add_lwpolyline([(0,0),(20,0),(20,200),(0,200)],close=True,dxfattribs={'layer':'OUTLINE'})
    for y in centres:m.add_circle((10,y),drill/2,dxfattribs={'layer':'PILOT_BLIND'})
    path=out/'DXF'/f'A02_{side}.dxf'
    doc.saveas(path)
    assert not ezdxf.readfile(path).audit().has_errors

svg=svg[:2]
label(16,18,'PCB160    /    Z40     •     A02     /     2 шт.',3.5,True,teal)
label(16,31,'Квадрат 20 × 20 × 200',7,True)
for x,points,d,head in [(17,FRONT,2.5,'Рельс  •  M3'),(70,REAR,3.3,'Плиты  •  M4')]:
    label(x,45,head,3.6,True)
    svg.append(f'<rect x="{x}" y="52" width="20" height="200" stroke="{ink}" fill="none" stroke-width=".2"/>')
    line(x+10,52,x+10,252,.1,teal)
    for u in points:
        y=252-u
        svg.append(f'<circle cx="{x+10}" cy="{y}" r="{d/2}" fill="none" stroke="{ink}" stroke-width=".18"/>')
        line(x+6,y,x+14,y,.12,teal)
        label(x+23,y+1.1,u,3.3)
    label(x,260,'НИЗ    /    0',3.3,True,teal)
label(117,45,'Оба торца  •  M5',3.6,True)
svg.append(f'<rect x="117" y="52" width="20" height="20" stroke="{ink}" fill="none" stroke-width=".2"/><circle cx="127" cy="62" r="2.1" fill="none" stroke="{ink}" stroke-width=".18"/>')
line(122,62,132,62,.12,teal)
line(127,57,127,67,.12,teal)
label(142,63,'центр 10 × 10',3.3)
for i,t in enumerate(['Глухие резьбы, мм','М3   •   сверло 2,5   /   резьба 10','М4   •   сверло 3,3   /   резьба 10','М5   •   сверло 4,2','Снизу резьба 11, сверху 16.','','База одна для обеих граней.','Перевернуть вокруг длинной','оси, сохраняя низ заготовки.','','Контроль нижнего М5','Глубина до острия сверла','не более 13 мм. Применить','донный метчик и проверить','полную резьбу на образце.','','Сверлить с ограничителем.','Шаблон для разметки.','После печати проверить','масштаб и центры.']):
    label(117,91+i*7,t,3.35,i in (0,10),teal if i in (0,10) else ink)
line(17,276,117,276,.3)
for x in (17,117):line(x,273,x,279,.25)
label(123,277,'100 мм    /    A4    /    1:1',3.5,True)
svg.append('</svg>')
(out/'A02_A4.svg').write_text('\n'.join(svg)+'\n')
print('A01/A12 plate coordinates, A02 bar DXFs and 15 taps OK')
