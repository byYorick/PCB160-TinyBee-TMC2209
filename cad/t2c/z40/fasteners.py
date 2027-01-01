"""One purchase list for all screws of the modeled structure. Check recesses against exported meshes."""
import json,gzip,csv,collections
from pathlib import Path
import numpy as np
D=Path(__file__).parent;O=D/'out'
scene=json.loads(gzip.decompress((O/'2040'/'scene.json.gz').read_bytes()))[1]
parts=json.loads((O/'mesh.json').read_text())[1]
mesh={n:np.asarray(vs) for n,m,g,vs,fs in scene}
zmesh={n:np.asarray(vs) for n,m,g,mov,vs,fs in parts}
rows=[]
def joint(axis,name,qty,d,L,seat,engage,access,iso='4762'):
    rows.append([axis,name,qty,'ISO '+iso,'M%d×%d'%(d,L),3 if iso=='7380-1' else {3:'2,5',4:3,5:4,6:5}[d],seat,engage,access])
joint('X','Рельсы к профилям',28,3,10,'Ø6×3,5 заводская','3,3 в Т-гайке','Спереди до кареток')
joint('X','Пластина к профилям',24,5,10,'Ø10,5×4 с тыла','3,8 в Т-гайке','С тыла. Низкая полукруглая головка','7380-1')
joint('X','Щеки через пластину в профили',14,5,20,'Ø9,5×6 с тыла','3,8 в Т-гайке','С тыла после установки балки')
joint('X','Подошвы к щекам',4,5,20,'Ø9,5×5,5 снизу','15,5 в щеке','Снизу до монтажа на PETG')
joint('X','Подошвы к стойкам',4,6,30,'Ø11,5×6,4 сверху','5 в квадратной гайке','Сверху до установки балки')
joint('Y','Рельсы к профилям',24,3,10,'Ø6×3,5 заводская','3,3 в Т-гайке','Сверху до установки стола')
joint('Y','Основание и подкладки к профилям',8,5,75,'Снаружи, две шайбы 1,5 и 1','4 в Т-гайке','Снизу, доступ через кольцевые опоры')
joint('Y','Стол к кареткам',16,3,12,'Ø6,5×3,3 сверху','3,3 в каретке','До подложки POM')
joint('Y','Стол к кронштейну гайки',2,4,50,'Ø8×4,5 сверху','3,2 в гайке, выступ 0,3','До подложки. Сверить длину по факту')
joint('Y','Подложка POM к столу',4,4,12,'Ø8×4,5 сверху','6,5 в столе','Резьба M4 в столе. Проверить после выравнивания POM')
joint('Y','Гайка Tr8×2 к кронштейну',4,3,25,'Открытые на фланце','2,4 в гайке','До стола, удерживать гайку')
joint('Y','Мотор к кронштейну',4,3,12,'Открытые на кронштейне','4 в моторе','До стола, уточнить глубину двигателя')
joint('Y','Лапки привода и кожуха к основанию',4,5,60,'Открытые на лапках','4 в гайке','Сверху и снизу, до стола')
joint('Рама','Боковые стойки к бочонкам',6,6,90,'Наружные с шайбой 1,6','10 по центру бочонка','Снаружи, полная резьба на конце не менее 13 мм')
zseat=[
('Ø6×3,2 спереди','До проставок A02'),('Ø6×3,2 спереди','До рельсов G01'),
('Ø6×4,5 по модели','Заводская на G01. Проверить по рельсу'),('Ø6×3,2 спереди','До хомута'),
('Открытая на крышке A08','До муфты и двигателя'),('Ø6,2×3,2 снизу','До установки фланца A09'),
('Ø8×4,4 спереди','До хомута'),('Ø8×4,5 с тыла','До крепления A01 к X'),
('Ø7,8×4,5 с тыла','До установки опоры с винтом'),('Ø8×4,5 сверху','Сверху по сторонам мотора'),
('Ø9,5×5,5 спереди','До шпинделя'),('Ø10×10 от плоскости спереди','Снаружи после установки шпинделя'),
('Ø8×4,5 с тыла','Соединить с A02 до установки на станок')]
with (D/'BOM.csv').open(encoding='utf-8-sig') as f:
    for key,desc,count,target,engagement in list(csv.reader(f,delimiter=';'))[1:]:
        if not key.startswith('F'):continue
        d,L=map(int,desc.split(' M')[1].split('×'))
        seat,access=zseat[int(key[1:])-1]
        joint('Z',key+' '+target,int(count),d,L,seat,engagement,access)
counts=collections.Counter()
for r in rows:counts[(r[3],r[4])]+=r[2]
assert sum(counts.values())==244
for filename,head,body in [('Fasteners.csv',['Узел','Соединение','Шт','Стандарт','Винт','Шестигранник, мм','Цековка Ø×глубина, мм','Номинальный заход, мм','Доступ'],rows),('Buy_screws.csv',['Стандарт','Размер','Шт без запаса'],[[*k,n] for k,n in sorted(counts.items())])]:
    with (O/filename).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';',lineterminator='\n');w.writerow(head);w.writerows(body)
print('Joint list:',sum(counts.values()),'screws including 98 on Z, excluding unmodeled X drive and electrical accessories')
def test(collection,prefix,qty,ax,sign,plane,expected):
    a=[sign*plane-(sign*vs[:,ax]).max() for n,vs in collection.items() if n.startswith(prefix)]
    assert len(a)==qty and abs(min(a)-expected)<.01 and abs(max(a)-expected)<.01,(prefix,len(a),min(a or [-1]))
    print(prefix,qty,'head recess mm',round(min(a),3))
for r in [('X_M3_',28,1,-1,90,.5),('Y_M3_',24,2,1,64,.5),('X_LowM5_',24,1,1,126,1.25),('X_EndM5_',14,1,1,138,1),('X_FootM5_',4,2,-1,182,.5),('X_bolt_',4,2,1,192,.4),('M3_carriages',1,2,1,81,.3),('M4_holder',1,2,1,81,.5),('M4_pad',1,2,1,91,.5)]:test(mesh,*r)
for r in [('X_M3x',16,1,-1,75,.2),('bar_M',12,1,-1,55,.2),('rail_M',14,1,-1,47,1.5),('truck_M',16,1,-1,30,.2),('motor_M',4,2,-1,340,.2),('nut_M',4,1,-1,30,.4),('stop_M',4,1,1,85,.5),('support_M',4,1,1,85,.5),('bridge_M',4,2,1,348,.5),('mount_M',4,1,-1,.5,.5),('cap_M',4,1,-1,-30,5),('tie_M',8,1,1,85,.5)]:test(zmesh,*r)
print('A06 minimum clearance at bevel, mm',round(30-(41-35)*7/11-25,3))
assert sum(n.startswith('X_RailNut_') or n.startswith('Y_RailNut_') for n in mesh)==52
assert sum(n.startswith(('X_WebNut_','X_EndNut_','Y_FootNut_')) for n in mesh)==46
for n in ('Profile_0','Profile_1','X_2040_202','X_2040_242'):
    assert np.allclose(np.ptp(mesh[n],axis=0),[40,300,20] if n.startswith('P') else [388,20,40])
print('All four 40 mm faces carry rail slots. 52 x M3 and 46 x M5 T-nuts.')
