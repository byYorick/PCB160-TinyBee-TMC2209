"""PCB160 R01. Условные габариты, не детали для изготовления. Все размеры в мм."""
import cadquery as cq
from pathlib import Path
from itertools import combinations,product
import sys

here=Path(__file__).resolve().parent
project=here.parent
V=cq.Vector
def block(x,y,z,w,d,h):
    return cq.Solid.makeBox(w,d,h,V(x-w/2,y-d/2,z))
def rod(x,y,z,d,h):
    return cq.Solid.makeCylinder(d/2,h,V(x,y,z))

# Разбор STEP поставщика необязателен. Его геометрию не распространяем.
if len(sys.argv)>1:
    vendor=cq.importers.importStep(sys.argv[1]).val()
    b=vendor.BoundingBox()
    assert all(abs(x-y)<0.01 for x,y in zip([b.xlen,b.ylen,b.zlen],[100,74,291.5]))
    for y in [-40,34]:
        faces=[f for f in vendor.Faces() if f.geomType()=='PLANE' and abs(f.Center().y-y)<.001]
        r=max(faces,key=lambda f:f.Area()).BoundingBox()
        print('supplier plane',y,'local Z',round(r.zmin,2),round(r.zmax,2))
    print('supplier envelope',*(round(x,2) for x in (b.xlen,b.ylen,b.zlen)))

# Исходную Y не изменяем. Расчёт предельного габарита стола по STEP.
base=cq.importers.importStep(str(project/'build160/PCB160_Y.step')).val()
assert len(base.Solids())==90
def part(dx,dy,dz):
    s,=[p for p in base.Solids() if all(abs(getattr(p.BoundingBox(),axis)-v)<.001
           for axis,v in zip(('xlen','ylen','zlen'),(dx,dy,dz)))]
    return s
table,pad,blank=part(215,210,12),part(205,200,10),part(180,180,1.6)
for p,density in zip([table,pad,blank],[2700,1410,1850]):
    print('material proxy kg',round(p.Volume()*density/1e9,4))
assert abs(blank.BoundingBox().zmax-92.6)<1e-5
travel=90
beam_z=182
mid=222
# В демонстрационном STEP выбран средний Z и вылет 16.
pieces={}
def add(name,s,color):
    assert s.isValid() and s.Volume()>0
    pieces[name]=(s,color)
metal='#8198af'
dark='#394e64'
accent='#0c8987'
baseplate=block(0,0,-16,430,440,16)
for x,y in [(-26,115),(26,115),(-18,-128),(18,-128)]:
    baseplate=baseplate.cut(rod(x,y,-9,16,10))
add('Support_relief_only',baseplate,dark)
for side in [-1,1]:
    add(f'Post_{side}',block(175*side,154,0,60,80,beam_z),dark)
add('Beam_4080_envelope',block(0,174,beam_z,410,40,80),metal)
# Пары направляющая/каретка показаны одним габаритом высотой 13, без внутренних деталей.
for z in [202,242]:
    add(f'X_guide_{z}',block(0,150,z-6,350,8,12),dark)
    for x in [-32,32]:
        add(f'X_block_{x}_{z}',block(x,143.5,z-13.5,45.4,5,27),accent)
add('Backplate',block(0,135,mid-102,120,12,204),metal)
# Основание 204. Локальный центр поставщика z=-55. Нос 11,5, верх 76.
add('Z_fixed',block(0,98,mid-102,100,62,204),dark)
add('Z_drive_upper_limit',block(0,98,mid+102,58,58,76),dark)
add('Z_lower_end',block(0,98,mid-113.5,20,20,11.5),dark)
add('Z_slide',block(0,61,mid-40,100,12,80),accent)
add('Frontplate',block(0,50,mid-40,100,10,80),metal)
add('Clamp_assumed',block(0,5,mid-15,90,80,30).cut(rod(0,0,mid-16,52,32)),accent)
nose=mid-100
add('D52_assumed',rod(0,0,nose+47,52,90),metal)
add('Fan_limit',rod(0,0,nose+137,56,38),dark)
add('Neck_limit',rod(0,0,nose+14,26,33),metal)
add('ER11_limit',rod(0,0,nose,19,14),dark)
add('Cutter',rod(0,0,nose-16,3.175,16),'#cc8034')
for (a,(sa,_)),(b,(sb,_)) in combinations(pieces.items(),2):
    r,t=sa.BoundingBox(),sb.BoundingBox()
    if all(min(getattr(r,i+'max'),getattr(t,i+'max'))-max(getattr(r,i+'min'),getattr(t,i+'min'))>1e-5 for i in 'xyz'):
        assert sa.intersect(sb).Volume()<1e-5,(a,b)
for k,(s,_) in pieces.items():
    if s.BoundingBox().zmin<=92.6:
        assert s.intersect(base).Volume()<1e-5,k
# Аналитические минимумы по непрерывному ходу. Прижимы и коммуникации не заданы.
r=table.BoundingBox()
x_inner=175-30
gaps={'table-post':x_inner-r.xmax,'X-plate-post (projection X)':x_inner-(90+60),
      'X-plate-post (Y)':154-141,'X-rail end':175-(90+32+45.4/2),
      'module underhang to board':mid-113.5-92.6,'slide reserve':(100-40)/2,
      'nut to board at bottom':nose-20-92.6,'support fore/aft':220-(r.ymax+90)}
# Проекции могут пересекаться, если ортогональное разделение положительно.
assert all(v>0 for k,v in gaps.items() if k!='X-plate-post (projection X)')
for k,v in gaps.items():print(k,round(v,2))
for tool,out in [('engraver',12),('mill',16),('drill',22)]:
    low,high=nose-20-out,nose+20-out
    assert low<=90 and high>=96.2
    print(tool,'tip window',low,high,'Z shift at copper',round(92.6+out-nose,2))
    for wx,wy in product((0,5,10,90,170,175,180),repeat=2):
        for y in (wy,180-wy):
            assert abs(wx-90)<=90 and abs(90-y)<=travel
print('XY centre reach OK. No fixtures, cables, extraction, tolerance or load model.')
if globals().get('EXPORT_LAYOUT', True):
    asm=cq.Assembly(name='PCB160_R01_ENVELOPES_ONLY')
    asm.add(base,name='Y_reference',color=cq.Color('#adc6c5'))
    for name,(s,c) in pieces.items():asm.add(s,name=name,color=cq.Color(c))
    out=here/'PCB160_layout_review.step'
    asm.export(str(out))
    solids=cq.importers.importStep(str(out)).solids().vals()
    assert len(solids)==90+len(pieces) and all(p.isValid() for p in solids)
    print(out.name,len(solids),'valid solids')
    # Тот же формат сеток, что в render.py. Файл промежуточный.
    import json
    palette,meshes=json.loads((project/'build160/scene.json').read_text())
    for name,(s,c) in pieces.items():
        palette[name]=c
        vs,fs=s.tessellate(.09,.18)
        meshes.append([name,name,0,[p.toTuple() for p in vs],fs])
    (here/'scene.json').write_text(json.dumps([palette,meshes],separators=(',',':')))
