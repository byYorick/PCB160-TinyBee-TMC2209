"""Publish measured CAD tip clearances, with a conservative 0.5 mm axial allowance."""
from pathlib import Path
import csv,json,collections
O=Path(__file__).parent/'out'
def read(p):
    with (O/p).open(encoding='utf-8-sig') as f:return list(csv.reader(f,delimiter=';'))
def write(p,data):
    with (O/p).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=';',lineterminator='\n').writerows(data)
joints=read('Fasteners.csv')[1:]
tips=read('tips.csv')
groups=list(dict.fromkeys(r[0] for r in tips))
assert len(groups)==len(joints)==37 and len(tips)==355
def fmt(x):return ('%g'%round(x,4)).replace('.',',')
def assess(room):
    if room<=1e-6:return 'Упор'
    if room<.499999:return 'Менее 0,5'
    return 'Есть запас'
def category(prefix):
    if prefix in ('M3_carriages','X_M3x','truck_M'):return 'Каретка'
    if prefix in ('X_MotorBolt_','YD_MotorBolt_','motor_M'):return 'Двигатель'
    if prefix in ('X_ExtBolt_','Y_PadBolt_','X_EndM5_','X_LowM5_','X_PlateBolt_','Y_TopBolt_'):return 'Паз'
    if prefix in ('X_M3_','Y_M3_','rail_M'):return 'Рельс'
    return 'Прочее'
summary=[['Ось','Соединение','Шт','Стандарт','Покупка','Длина в сборке, мм','Запас CAD, мм','Покупка +1 мм','Покупка +2 мм','Контроль','Цековка','Заход в сборке']]
detail=[['Соединение','Имя STEP','№ тела','X конца','Y конца','Z конца','Длина под головкой, мм','До упора, мм','Препятствие в пределах 3 мм','Покупка +1 мм','Покупка +2 мм']]
dataset=[]
for i,(prefix,row) in enumerate(zip(groups,joints)):
    axis,name,cnt,iso,size,hexsize,seat,engage,access=row
    subset=[r for r in tips if r[0]==prefix]
    assert len(subset)==int(cnt)
    assert len(set(r[6] for r in subset))==1
    fitted=float(subset[0][6]);stock=float(size.split('×')[1])
    gap=min(float(r[7]) for r in subset)
    def distance(v):return '≥3' if v>=3 else fmt(v)
    kind=category(prefix)
    risk={'Каретка':'Подгонка по глубине резьбы','Двигатель':'Обмерить мотор до затяжки','Паз':'Проверить реальный паз и Т-гайку','Рельс':'Проверить заводскую цековку','Прочее':'Проверить длину и полную резьбу'}[kind]
    if prefix=='YD_CapBolt_':risk='Передняя крышка 6, задняя 4 мм'
    assert gap>=.5 and 0<=stock-fitted<.31
    summary.append([axis,name,cnt,iso,size,fmt(fitted),distance(gap),*[assess(gap+fitted-stock-e) for e in [1,2]],risk,seat,engage])
    for key,n,j,x,y,z,L,v,h in subset:
        detail.append([axis+' · '+name,n,j,*[fmt(float(b)) for b in (x,y,z,L)],distance(float(v)),h or '—',*[assess(float(v)+fitted-stock-e) for e in [1,2]]])
    # Clamp allowance to scanned range. Never extrapolate beyond 3 mm.
    pack={'M3_carriages':8.7,'X_M3x':6.8,'truck_M':8.8,'X_MotorBolt_':4.8,'YD_MotorBolt_':4.8,'motor_M':4.8,
          'X_ExtBolt_':19.4,'Y_PadBolt_':6.4,'X_EndM5_':6.4,'X_LowM5_':4.4,'X_PlateBolt_':4.8,'Y_TopBolt_':4.8,
          'X_M3_':4.5,'Y_M3_':4.5,'rail_M':3.5}.get(prefix)
    dataset.append(dict(axis=axis,name=name,n=int(cnt),iso=iso,size=size,seat=seat,engage=engage,stock=stock,fitted=fitted,gap=gap,kind=kind,risk=risk,pack=pack))
for i in [-2,-1]:
    counts=collections.Counter(r[i] for r in detail[1:])
    print('Purchased screw +',i+3,'mm:',dict(counts))
    assert counts == (collections.Counter({'Есть запас':307,'Упор':48}) if i==-2 else
                      collections.Counter({'Есть запас':241,'Упор':106,'Менее 0,5':8}))
write('Screw_limits.csv',summary)
write('Screw_positions.csv',detail)
template=(O.parent/'screws.html').read_text()
(O/'Screw_check.html').write_text(template.replace('/*DATA*/',json.dumps(dataset,ensure_ascii=False)))
