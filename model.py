"""PCB100 и PCB160: механика оси Y. CadQuery 2.7.0. мм. +Y к двигателю, Z вверх."""
from pathlib import Path
import math, json, os
import cadquery as cq
import ezdxf
from cadquery import Vector as V
SIZE=int(os.environ.get("PCB",100))
assert SIZE in (100,160)
big=SIZE==160
name0=f'PCB{SIZE}_Y'
OUT=Path(os.environ.get('OUT','build160' if big else 'build')); ST=OUT/'STL'; DX=OUT/'DXF'
for d in [OUT,ST,DX]:d.mkdir(exist_ok=True,parents=True)
# Размеры конкретных компонентов надо сверить до изготовления.
B=280 if big else 260
T=16
PITCH=144 if big else 112
RAIL=300 if big else 250
PROFILE=max(B,RAIL)
L=45.4; BLOCKS=56
TRAVEL=180 if big else 130
DW,DL,DT=(215,210,12) if big else (165,155,8)
MFACE,SHAFT=(136,270) if big else (122,250)
Z=43; MOTOR=42.3; MOTOR_L=48
PAD=10
PW,PL=(205,200) if big else (145,140)
blank=SIZE+20
pin=(blank-10)/2
NUT_BODY=10.2; NUT_FLANGE=22; NUT_PCD=16
table_z=T+40+13; top=table_z+DT; rail_z=T+40
D=BLOCKS/2; S=PITCH/2; J=TRAVEL/2; E=B/2
assert J+D+L/2<RAIL/2 and D*2>L
assert Z+MOTOR/2<table_z and MFACE-SHAFT>-E
assert MFACE-SHAFT < -J-20 and S+10+3.4 < DW/2
def box(x,y,z,w,d,h,r=0):
 a=cq.Workplane('XY').box(w,d,h,centered=(True,True,False))
 if r:a=a.edges('|Z').fillet(r)
 return a.val().translate(V(x,y,z))
def cyl(x,y,z,d,h):return cq.Solid.makeCylinder(d/2,h,V(x,y,z))
def shaft(y,z,d,l,x=0):return cq.Solid.makeCylinder(d/2,l,V(x,y,z),V(0,1,0))
def hole(x,y,z,d,h):return cyl(x,y,z-0.1,d,h+.2)
def sidehole(x,y,z,d,h):return shaft(y-.1,z,d,h+.2,x)
def hexnut(x,y,z,b,h):
 a=cq.Workplane('XY').polygon(6,b*2/math.sqrt(3)).extrude(h).val()
 return a.translate(V(x,y,z))
def both(v):return [-v,v]
def bolts(x,y,z,head,deep,shank,length):
 return cyl(x,y,z,head,deep).fuse(cyl(x,y,z-length,shank,length))
A=cq.Assembly(name=name0)
colors={'teal':'#11786F','mount':'#125E5C','steel':'#BCCAD2','rail':'#8796AB','dark':'#293749','black':'#152532','brass':'#EBB555','copper':'#D17C43','ivory':'#F2EBD6','blue':'#245A77','red':'#B84126'}
visual=[]; geometry={}; printed=[]
def add(name,obj,mat,group=0):
 assert obj.isValid() and obj.Volume()>0,name
 geometry[name]=obj
 col=colors[mat];A.add(obj,name=name,color=cq.Color(*[int(col[i:i+2],16)/255 for i in [1,3,5]]))
 vs,fs=obj.tessellate(.09,.18)
 visual.append([name,mat,group,[[round(n,4) for n in p.toTuple()]for p in vs],fs])
 return obj
def pack(shapes):return cq.Compound.makeCompound(shapes)
def printpart(name,o,rx=0):
 if rx:o=o.rotate((0,0,0),(1,0,0),rx)
 bb=o.BoundingBox();o=o.translate(V(-bb.xmin,-bb.ymin,-bb.zmin))
 assert len(o.Solids())==1 and o.isValid(),name
 o.exportStl(str(ST/(name+'.stl')),tolerance=.025,angularTolerance=.11)
 printed.append((name,*[round(n,2) for n in (bb.xlen,bb.ylen,bb.zlen)],round(o.Volume()/1000,2)))
# Основание. Поперечины шире в зонах винта. Шесть точек крепления на жёсткую плиту.
base=box(0,0,0,B,B,T,8)
cuts=[]
for x in both(1):
 for y in both(1):
  cuts+=[box(x*(S+E-6)/2,y*56,-1,E-22-S-16,88,T+2,6),
         box(x*(S-15)/2,y*49,-1,S-15+1,74,T+2,6)]
# Средние окна удаляют центральную перемычку по X. Каждый вырез общий на обе половины.
cuts=[i for i in cuts if abs(i.Center().x)>S]+[box(0,y,-1,2*(S-15),74,T+2,6)for y in both(49)]
for x in both(E-11):
 for y in [-105,0,105]:cuts.append(hole(x,y,0,6.6,T))
def lower(x,y):return [hole(x,y,0,5.6,T),hole(x,y,0,11,6)]
profile_holes=[(x,y) for x in both(S) for y in [-E+18,-39,39,E-18]]
bracket_holes=[(x,MFACE-21)for x in both(26)]
guard_holes=[(x,-E+12) for x in both(18)]
for x,y in profile_holes:cuts+=lower(x,y)
for x,y in bracket_holes+guard_holes:cuts.append(hole(x,y,0,5.6,T))
base=base.cut(*cuts)
add('01_Frame',base,'teal');printpart('01_Ender_base',base)
# Брус 2040 с условными пазами 6 мм вдоль обеих узких граней.
for i,x in enumerate(both(S)):
 b=box(x,0,T,20,PROFILE,40)
 for z in [T-.5,T+35.5]:b=b.cut(box(x,0,z,6,PROFILE+2,5))
 for z in [T+4,T+32]:b=b.cut(box(x,0,z,12,PROFILE+2,4))
 add('Profile_'+str(i),b,'steel')
 rail=box(x,0,rail_z,12,RAIL,8)
 holes=[];screws=[]
 for yy in range(RAIL//25):
  y=(yy-(RAIL//25-1)/2)*25
  holes.extend([hole(x,y,rail_z,3.5,8),hole(x,y,rail_z+4.5,6,3.5)])
  screws.append(bolts(x,y,rail_z+4.5,5.5,3,3,10))
 add('Rail_'+str(i),rail.cut(*holes),'rail')
 add('Rail_screws_'+str(i),pack(screws),'dark')
add('Profile_bolts',pack([bolts(x,y,0,9.5,5,5,16).rotate((x,y,0),(x+1,y,0),180).translate((0,0,6))for x,y in profile_holes]),'dark')
# Неподвижный кронштейн, торец мотора Y=MFACE. Два болта M5, усиления вне корпуса NEMA.
foot=box(0,MFACE-16,T,74,32,7)
web=box(0,MFACE-4,T,74,8,49)
def rib(x):
 return cq.Workplane('YZ',origin=(x-3,0,0)).polyline([(MFACE-32,T+7),(MFACE-8,T+7),(MFACE-8,T+45)]).close().extrude(6).val()
bracket=foot.fuse(web,rib(-34),rib(34)).clean()
mholes=[(x,Z+k)for x in both(15.5)for k in both(15.5)]
bracket=bracket.cut(sidehole(0,MFACE-8,Z,23,8),*[sidehole(x,MFACE-8,z,3.6,8)for x,z in mholes],*[hole(x,y,T,5.6,7)for x,y in bracket_holes])
add('02_Motor_mount',bracket,'mount');printpart('02_K1C_motor',bracket,-90)
motor=box(0,MFACE+MOTOR_L/2,Z-MOTOR/2,MOTOR,MOTOR_L,MOTOR,2)
motor=motor.fuse(shaft(MFACE-2,Z,22,2)).cut(*[sidehole(x,MFACE,z,3,5)for x,z in mholes])
add('NEMA17',motor,'black')
add('Motor_screws',pack([shaft(MFACE-11,z,5.5,3,x).fuse(shaft(MFACE-8,z,3,12,x))for x,z in mholes]),'steel')
add('T8x2',shaft(MFACE-SHAFT,Z,8,SHAFT-2),'rail')
# Кожух свободного конца. К винту не прикасается.
guard=box(0,-E+12,T,50,20,7,3).fuse(box(0,-E+10,T,26,20,40,2)).clean()
guard=guard.cut(sidehole(0,-E-1,Z,17,22),*[hole(x,y,T,5.6,7)for x,y in guard_holes])
add('03_Guard',guard,'teal');printpart('03_K1C_guard',guard)
add('M5_mount',pack([bolts(x,y,T+7,9.5,5,5,30)for x,y in bracket_holes+guard_holes]),'dark')
add('M5_nuts',pack([hexnut(x,y,-5,8,5).cut(hole(x,y,-5,5,5))for x,y in bracket_holes+guard_holes]),'steel')
# Держатель гайки. Крепление двумя M4 через стол.
lo=Z-13
holder=box(0,0,lo,50,18,table_z-lo,1.5)
rc=NUT_PCD/2/math.sqrt(2);flange=[(x,Z+z)for x in both(rc)for z in both(rc)]
holder=holder.cut(sidehole(0,-9,Z,10.8,18),*[sidehole(x,-9,z,3.4,18)for x,z in flange],*[hole(x,0,lo,4.5,table_z-lo)for x in both(18)])
add('04_Nut_bracket',holder,'mount',1);printpart('04_K1C_nut',holder,90)
nut=shaft(-12.5,Z,NUT_FLANGE,3.5).fuse(shaft(-9,Z,NUT_BODY,11.5))
nut=nut.cut(sidehole(0,-12.5,Z,8.05,15),*[sidehole(x,-12.5,z,3.4,3.5)for x,z in flange])
add('Brass_nut',nut,'brass',1)
add('Nut_screws',pack([shaft(-15.5,z,5.5,3,x).fuse(shaft(-12.5,z,3,25,x),shaft(9,z,6,2.4,x))for x,z in flange]),'dark',1)
# Каретки (огибающие с каналом рельса)
taps=[(x+i,y+j)for x in both(S)for y in both(D)for i in both(10)for j in both(10)]
blocks=[];ends=[]
for x in both(S):
 for y in both(D):
  b=box(x,y,rail_z+3,27,L,10,1).cut(box(x,y,rail_z+2,12.2,L+2,6.1))
  b=b.cut(*[hole(x+i,y+j,table_z-4,3.1,4)for i in both(10)for j in both(10)])
  blocks.append(b)
add('MGN12H',pack(blocks),'blue',1)
# Стол: фрезерованные выборки под головки DIN 912.
corner=[(x,y)for x in both(95 if big else 65)for y in both(83 if big else 59)]
table=box(0,0,table_z,DW,DL,DT,4);tcuts=[]
for x,y in taps:tcuts.extend([hole(x,y,table_z,3.5,DT),hole(x,y,top-3.3,6.5,3.3)])
for x in both(18):tcuts.extend([hole(x,0,table_z,4.5,DT),hole(x,0,top-4.5,8,4.5)])
for x,y in corner:tcuts.append(hole(x,y,table_z,3.3,DT))
table=table.cut(*tcuts)
add(f'Table_{DW}x{DL}',table,'steel',2)
add('M3_carriages',pack([bolts(x,y,top-3.3,5.5,3,3,DT)for x,y in taps]),'dark',2)
add('M4_holder',pack([bolts(x,0,top-4.5,7,4,4,50 if big else 45).fuse(hexnut(x,0,lo-3.2,7,3.2))for x in both(18)]),'dark',2)
pad=box(0,0,top,PW,PL,PAD,3)
for x,y in corner:pad=pad.cut(hole(x,y,top,4.5,PAD),hole(x,y,top+PAD-4.5,8,4.5))
for x in both(pin):pad=pad.cut(cyl(x,0,top+1.2,3,9))
add('POM_spoilboard',pad,'ivory',3)
add('M4_pad',pack([bolts(x,y,top+PAD-4.5,7,4,3.25,12)for x,y in corner]),'dark',3)
pcb=box(0,0,top+PAD,blank,blank,1.6)
pcb=pcb.cut(hole(-pin,0,top+PAD,3.05,2),cq.Workplane('XY',origin=(pin,0,top+PAD-.1)).slot2D(3.7,3.05).extrude(2).val())
add('FR4_blank',pcb,'copper',4)
add('Pins',pack([cyl(x,0,top+1.2,3,10)for x in both(pin)]),'rail',4)
# Проба размеров до долгой печати. Слева направо — M5, M4, M3, хвост гайки.
test=box(0,0,0,68,22,T,2).cut(*lower(-24,0),hole(-9,0,0,4.5,T),hole(4,0,0,3.4,T),hole(21,0,0,10.8,T))
printpart('00_Fit_test',test)
# Виды сверху в DXF. Начало каждого чертежа — левый передний угол.
def drawing(name,w,h,r):
 doc=ezdxf.new('R2010',units=ezdxf.units.MM);m=doc.modelspace()
 doc.layers.add('OUTLINE',color=7)
 m.add_lwpolyline([(r,0,0),(w-r,0,.41421356237),(w,r,0),(w,h-r,.41421356237),(w-r,h,0),(r,h,.41421356237),(0,h-r,0),(0,r,.41421356237)],format='xyb',close=True,dxfattribs={'layer':'OUTLINE'})
 def holes(ids,diam,layer,colour):
  doc.layers.add(layer,color=colour)
  for x,y in ids:m.add_circle((x+w/2,y+h/2),diam/2,dxfattribs={'layer':layer})
 if name=='table':
  holes(taps,3.5,'THRU_D3_5',1);holes(taps,6.5,'TOP_D6_5_DEPTH3_3',3)
  holes([(x,0)for x in both(18)],4.5,'THRU_D4_5',4);holes([(x,0)for x in both(18)],8,'TOP_D8_DEPTH4_5',5)
  holes(corner,3.3,'DRILL_D3_3_TAP_M4',6)
 if name=='pad':
  holes(corner,4.5,'THRU_D4_5',4);holes(corner,8,'TOP_D8_DEPTH4_5',5)
  holes([(x,0)for x in both(pin)],3,'PIN_D3_DEPTH8_8',1)
 if name=='blank':
  holes([(-pin,0)],3.05,'LOCATE',1)
  a=w-5;b=h/2
  m.add_lwpolyline([(a-.325,b-1.525,0),(a+.325,b-1.525,1),(a+.325,b+1.525,0),(a-.325,b+1.525,1)],format='xyb',close=True,dxfattribs={'layer':'LOCATE'})
  doc.layers.add(f'PCB_{SIZE}_REFERENCE',color=3)
  m.add_lwpolyline([(10,10),(w-10,10),(w-10,h-10),(10,h-10)],close=True,dxfattribs={'layer':f'PCB_{SIZE}_REFERENCE'})
 doc.set_modelspace_vport(height=h*1.25,center=(w/2,h/2))
 file=DX/(name+'.dxf');doc.saveas(file);assert not ezdxf.readfile(file).audit().errors
drawing('table',DW,DL,4);drawing('pad',PW,PL,3);drawing('blank',blank,blank,0.01)
# Измерение зазоров по габаритным параллелепипедам на всём непрерывном ходе.
# Пары с сопряжениями рельс–каретка и винт–гайка проверяются отдельно.
def verify():
 misses=[]
 for na,_,a,_v,_f in visual:
  if a==0:continue
  for nb,_,b,_,_ in visual:
   if b!=0 or (na=='MGN12H' and nb.startswith('Rail_')) or (na in ['04_Nut_bracket','Brass_nut','Nut_screws'] and nb=='T8x2'):continue
   for sa in geometry[na].Solids():
    r=sa.BoundingBox()
    for sb in geometry[nb].Solids():
     u=sb.BoundingBox()
     if min(r.xmax-u.xmin,u.xmax-r.xmin,r.zmax-u.zmin,u.zmax-r.zmin,r.ymax+J-u.ymin,u.ymax-r.ymin+J)>1.e-5:misses.append((na,nb))
 print('Envelope flags',set(misses))
 assert not misses
 for n in ['04_Nut_bracket','Brass_nut','Nut_screws']:
  assert geometry[n].intersect(geometry['T8x2']).Volume()<1.e-5
 for n in ['Rail_0','Rail_1','Rail_screws_0','Rail_screws_1']:
  assert geometry['MGN12H'].intersect(geometry[n]).Volume()<1.e-5
 print('rail reserve',RAIL/2-D-L/2-J,'table to motor',table_z-Z-MOTOR/2,'table to mount',table_z-T-49)
 print(printed,flush=True)
verify()
A.export(str(OUT/(name0+'.step')))
(OUT/'scene.json').write_text(json.dumps([colors,visual],separators=(',',':')))
if os.getenv("CHECK"):
 from itertools import combinations
 collisions=[]
 for (n,a),(m,b) in combinations(geometry.items(),2):
  r,u=a.BoundingBox(),b.BoundingBox()
  if min(r.xmax-u.xmin,u.xmax-r.xmin,r.zmax-u.zmin,u.zmax-r.zmin,r.ymax-u.ymin,u.ymax-r.ymin)>1.e-5:
   v=a.intersect(b).Volume()
   if v>1.e-4:collisions.append((n,m,round(v,5)))
 print('Static overlaps:',collisions)
 assert not collisions
print('Ready')
