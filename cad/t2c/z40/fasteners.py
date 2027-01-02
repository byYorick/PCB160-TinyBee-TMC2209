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
for a,q in [('X',28),('Y',24)]:
    joint(a,'Планки в оба паза',q,3,10,'Ø6,2×3,2 со стороны рельса','3 в Т-гайке','До рельсов')
joint('Y','Подкладка к профилю',20,5,12,'Ø9,5×5,6 снизу','3,4 в Т-гайке','До посадки на раму')
joint('X','Консоль через прокладку и щёку',4,5,25,'Ø10,5×4,6 с тыла','3,4 в Т-гайке','После крепления правой опоры. Низкая головка','7380-1')
joint('X','Крышки опор винта',8,3,12,'Открытые','8 в корпусе','До установки между стойками')
joint('X','Корпуса к щекам',8,3,14,'Ø6,2×3,2 с тыла','5,2 в корпусе','До установки консоли')
joint('X','Мотор к фланцу',4,3,8,'Ø6,2×3,2 слева','3,2 в моторе','До соединения с консолью')
joint('X','Консоль к фланцу',3,4,16,'Ø8×4,5 с тыла','12,5 в торце','После центровки валов')
joint('X','Рельсы к планкам',28,3,10,'Ø6×3,5 заводская','5,5 в планке','Спереди до кареток')
joint('X','Пластина к профилям',24,5,10,'Ø10,5×3,6 с тыла','3,4 в Т-гайке','С тыла. Низкая полукруглая головка','7380-1')
joint('X','Щёки к профилям',10,5,12,'Ø9,5×5,6 с тыла','3,4 в Т-гайке','С тыла после установки балки')
joint('X','Подошвы к щекам',4,5,20,'Ø9,5×5,5 снизу','15,5 в щеке','Снизу до монтажа на PETG')
joint('X','Подошвы к стойкам',4,6,30,'Ø11,5×6,4 сверху','5 в квадратной гайке','Сверху до установки балки')
joint('Y','Рельсы к планкам',24,3,10,'Ø6×3,5 заводская','5,5 в планке','Сверху до установки стола')
joint('Y','Основание к подкладкам',8,5,55,'Снаружи, шайба 1,5','7,5 в подкладке','Снизу, доступ через кольцевые опоры')
joint('Y','Стол к кареткам',16,3,12,'Ø6,5×3,3 сверху','3,0 при L=11,7','До подложки POM')
joint('Y','Стол к бронзовой гайке',2,4,20,'Ø8×4,5 сверху','12,5 в бронзе','Сверху до подложки POM')
joint('Y','Подложка POM к столу',4,4,12,'Ø8×4,5 сверху','6,5 в столе','Резьба M4 в столе. Проверить после выравнивания POM')
joint('Y','Крышки опор винта',8,3,12,'Открытые на крышках','6 спереди, 8 сзади','До установки фланца и муфты')
joint('Y','Мотор к фланцу',4,3,8,'Ø6,2×3,2 спереди','3,2 в моторе','До соединения с проставками')
joint('Y','Фланец через проставки к задней опоре',4,5,65,'Ø9,5×6 с тыла','13 в корпусе','С тыла после крепления мотора')
joint('Y','Корпуса к основанию',4,5,90,'Ø9,5×8 сверху','4 в гайке, выступ 2','Сверху до стола. Под гайкой шайба 1')
joint('Рама','Боковые стойки к бочонкам',6,6,90,'Наружные с шайбой 1,6','10 по центру бочонка','Снаружи, полная резьба на конце не менее 13 мм')
zseat=[
('Ø6×3,2 спереди','До проставок A02'),('Ø6×6,2 спереди','До рельсов G01'),
('Ø6×4,5 по модели','Заводская на G01. Проверить по рельсу'),('Ø6×3,2 спереди','До хомута'),
('Открытая на крышке A08','До муфты и двигателя'),('Ø6,2×3,2 снизу','До установки фланца A09'),
('Ø8×4,4 спереди','До хомута'),('Ø8×4,5 с тыла','До крепления A01 и A12 к X'),
('Ø7,8×4,5 с тыла','До установки опоры с винтом'),('Ø8×4,5 сверху','Сверху по сторонам мотора'),
('Ø9,5×8 спереди','До шпинделя'),('Ø10×10 от плоскости спереди','Снаружи после установки шпинделя'),
('Ø8×4,5 с тыла','Соединить с A02 до установки на станок'),('Ø8×4,5 спереди','Гайка XN до установки A03')]
with (D/'BOM.csv').open(encoding='utf-8-sig') as f:
    for key,desc,count,target,engagement in list(csv.reader(f,delimiter=';'))[1:]:
        if not key.startswith('F'):continue
        d,L=map(int,desc.split(' M')[1].split('×'))
        seat,access=zseat[int(key[1:])-1]
        joint('X' if key in ('F01','F14') else 'Z',key+' '+target,int(count),d,L,seat,engagement,access)
counts=collections.Counter()
for r in rows:counts[(r[3],r[4])]+=r[2]
assert sum(counts.values())==355
for filename,head,body in [('Fasteners.csv',['Узел','Соединение','Шт','Стандарт','Винт','Шестигранник, мм','Цековка Ø×глубина, мм','Номинальный заход, мм','Доступ'],rows),('Buy_screws.csv',['Стандарт','Размер','Шт без запаса','Подгонка по месту'],[[*k,n,{'M3×10':'16 шт. F01 до 9,8','M3×12':'16 шт. стола Y до 11,7 и 16 шт. F04 до 11,8'}.get(k[1],'')] for k,n in sorted(counts.items())])]:
    with (O/filename).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';',lineterminator='\n');w.writerow(head);w.writerows(body)
print('Joint list:',sum(counts.values()),'screws including 106 on Z and XN, excluding electrical accessories')
def test(collection,prefix,qty,ax,sign,plane,expected):
    a=[sign*plane-(sign*vs[:,ax]).max() for n,vs in collection.items() if n.startswith(prefix)]
    assert len(a)==qty and abs(min(a)-expected)<.01 and abs(max(a)-expected)<.01,(prefix,len(a),min(a or [-1]))
    print(prefix,qty,'head recess mm',round(min(a),3))
for r in [('X_PlateBolt_',28,1,-1,98,.2),('Y_TopBolt_',24,2,1,56,.2),('Y_PadBolt_',20,2,-1,16,.6),
          ('X_ExtBolt_',4,1,1,150,1.85),('X_HousingBolt_',8,1,1,138,.2),('X_ElbowBolt_',3,1,1,150,.5),('X_MotorBolt_',4,0,-1,242,.2),('X_M3_',28,1,-1,90,.5),('Y_M3_',24,2,1,64,.5),('X_LowM5_',24,1,1,134,.85),('X_EndM5_',10,1,1,138,.6),('X_FootM5_',4,2,-1,182,.5),('X_bolt_',4,2,1,192,.4),('M3_carriages',16,2,1,81,.3),('YD_NutBolt_',2,2,1,81,.5),('YD_MotorBolt_',4,1,-1,183,.2),('YD_LinkBolt_',4,1,1,191,1),('YD_Anchor_',4,2,1,61,3),('M4_pad',4,2,1,91,.5)]:test(mesh,*r)
for r in [('travelnut_',4,1,-1,75,.5),('X_M3x',16,1,-1,75,.2),('bar_M',16,1,-1,55,3.2),('rail_M',14,1,-1,47,1.5),('truck_M',16,1,-1,30,.2),('motor_M',4,2,-1,340,.2),('nut_M',4,1,-1,30,.4),('stop_M',4,1,1,85,.5),('support_M',4,1,1,85,.5),('bridge_M',4,2,1,348,.5),('mount_M',4,1,-1,.5,3),('cap_M',4,1,-1,-30,5),('tie_M',8,1,1,85,.5)]:test(zmesh,*r)
print('A06 minimum clearance at bevel, mm',round(30-(41-35)*7/11-25,3))
assert sum(n.startswith('X_PlateNut_') or n.startswith('Y_TopNut_') for n in mesh)==52
assert sum(n.startswith(('X_WebNut_','X_EndNut_','Y_FootNut_')) for n in mesh)==58
for n in ('Profile_0','Profile_1','X_2040_212','X_2040_282'):
    assert np.allclose(np.ptp(mesh[n],axis=0),[40,300,20] if n.startswith('P') else [388,20,40])
def centred(profile,rail,prefix,index,qty):
    base=mesh[profile][:,index]
    mid=(base.min()+base.max())/2
    assert np.isclose(base.max()-base.min(),40)
    def centre(name):
        a=mesh[name][:,index]
        return (a.min()+a.max())/2
    assert abs(centre(rail)-mid)<.005
    bolts=[key for key in mesh if key.startswith(prefix)]
    assert len(bolts)==qty and all(abs(centre(key)-mid)<.005 for key in bolts)
    print(rail,qty,'screw axes, both margins 20.00 mm')
for h in (212,282):centred('X_2040_'+str(h),'X_guide_'+str(h),f'X_M3_{h}_',2,14)
for i in (0,1):centred(f'Profile_{i}',f'Rail_{i}',f'Y_M3_{i}_',0,12)
print('52 x M3 and 58 x M5 T-nuts.')
