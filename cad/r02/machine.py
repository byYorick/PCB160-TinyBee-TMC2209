"""PCB160 R02, dimensional concept. Origin and units follow model.py. Run from any directory."""
from pathlib import Path
import os, runpy, math, json, sys
from itertools import product, combinations
import cadquery as cq
from cadquery import Vector as V
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'out'
OUT.mkdir(exist_ok=True)
# Run the owner's generator in a separate output directory, never overwrite the verified files.
os.environ.update(PCB="160",OUT=str(OUT/'reference'))
os.environ.pop("CHECK",None)
old=runpy.run_path(str(ROOT/'model.py'))
B=old['box']
C=old['cyl']
def X(x,y,z,d,l):return cq.Solid.makeCylinder(d/2,l,V(x,y,z),V(1,0,0))
def Y(x,y,z,d,l):return cq.Solid.makeCylinder(d/2,l,V(x,y,z),V(0,1,0))
def pack(seq):return cq.Compound.makeCompound(list(seq))
def pair(v):return (-v,v)
palette=dict(teal='147f80',mount='0c5f68',steel='c0cad2',rail='909da8',dark='293844',
 black='1c252f',brass='c99a45',copper='d68047',ivory='edeada',blue='175569',red='ce4c33',
 base='344653',al='e1e5eb',cap='526372',aqua='20b5af',rubber='141b22',gold='e4a750',bit='536271',
 panel='c6d5d8',glass='9fdada',stop='e43c25')
objects={}
def add(n,s,col,g='fixed'):
    assert n not in objects and s.isValid() and s.Volume()>0,n
    objects[n]=(s,col,g)
for n,col,g,*_ in old['visual']:
    if n=='M4_pad':continue
    add(n,old['geometry'][n],col,('bed' if not g else 'table' if g<3 else 'stock'))
print('Y loaded',flush=True)

# Hex socket heads are shown as heads only unless noted. All coordinates in mm.
heads={}
def head(x,y,z,d=9,h=4,axis='z'):
    key=d,h
    if key not in heads:
        socket=cq.Workplane('XY').polygon(6,d*.55).extrude(h).val().translate((0,0,h*.43))
        heads[key]=C(0,0,0,d,h).cut(socket)
    a=heads[key]
    if axis=='front':a=a.rotate((0,0,0),(1,0,0),90)
    if axis=='back':a=a.rotate((0,0,0),(1,0,0),-90)
    if axis=='right':a=a.rotate((0,0,0),(0,1,0),90)
    if axis=='left':a=a.rotate((0,0,0),(0,1,0),-90)
    return a.translate((x,y,z))
def flange(x,y,z,d,h,opening):
    return C(x,y,z,d,h).cut(C(x,y,z-.2,opening,h+.4))
plate=B(0,0,-16,430,440,16,12)
plate=plate.cut(*[C(x,y,-9,16,10) for x,y in [(-26,115),(26,115),(-18,-128),(18,-128)]])
holes=list(product(pair(129),[-105,0,105]))
plate=plate.cut(*[C(x,y,-17,6.6,18) for x,y in holes])
add('Bedplate',plate,'base')
add('Anchor_screws',pack([head(x,y,16,11,5).fuse(C(x,y,-16,6,32)) for x,y in holes]),'rail')
add('Feet',pack(C(x,y,-32,36,16) for x,y in product(pair(182),pair(183))),'rubber')
add('Feet_trim',pack(flange(x,y,-24,37,3,36) for x,y in product(pair(182),pair(183))),'rail')
# Add four clamps in place of old pad screws. Ground shoulder rests on the pad.
clips=[]; fast=[]
for a,b in product(pair(1),repeat=2):
    x,y=95*a,83*b
    jaw=B(a*94,y,92.6,15,10,2.6,1.6).fuse(B(a*96,y,91,10,10,1.6,1)).clean()
    clips.append(jaw.cut(C(x,y,90,4.5,7)))
    fast.append(head(x,y,95.2,7,3).fuse(C(x,y,75.2,3.25,20)))
add('Board_clamps',pack(clips),'gold','stock')
add('Clamp_screws',pack(fast),'dark','stock')

# Portal. The 12 mm setback clears the X nut behind the saddle.
for i in pair(1):
    x=180*i
    add('Tower_'+str(i),B(x,166,12,50,80,170,4),'base')
    add('Shoe_'+str(i),B(x,108,0,66,212,12,5),'rail')
    web=cq.Workplane('YZ',origin=(x-7,0,0)).polyline([(12,12),(126,12),(126,175),(110,175),(12,36)]).close().extrude(14).val()
    cut=cq.Workplane('YZ',origin=(x-9,0,0)).polyline([(42,28),(108,28),(108,120)]).close().extrude(18).edges('|X').fillet(7).val()
    add('Rib_'+str(i),web.cut(cut),'teal')
    add('Foot_hardware_'+str(i),pack(head(x+u,y,12,10,5) for u,y in product(pair(19),[20,106])),'dark')
    add('Corner_plate_'+str(i),B(x,209,96,46,6,150,2),'teal')
    add('Corner_bolts_'+str(i),pack(head(x+u,212,z,9,4,'back') for u,z in product(pair(12),[117,165,202,238])),'dark')
beam=B(0,186,182,410,40,80)
beam=beam.cut(*[B(0,y,z-3.5,412,6,7) for y,z in product([166,206],[202,242])],
              *[B(0,186,z-3,412,7,6) for z in [182,262]],
              *[X(-206,186,z,10,412) for z in [202,242]])
add('Beam_4080',beam,'rail')
for i in pair(1):
    add('End_cap_'+str(i),B(i*206.5,186,182,3,40,80),'dark')
for z in (202,242):
    centers=[12.5+25*i for i in range(-7,7)]
    bar=B(0,162,z-6,350,8,12)
    bar=bar.cut(*[Y(x,157,z,6,5) for x in centers])
    add('X_guide_'+str(z),bar,'al')
    add('X_heads_'+str(z),pack(head(x,162,z,5.5,3,'front') for x in centers),'dark')
    for x in pair(39.5):
        tag=str(z)+'_'+str(x)
        shoe=B(x,158,z-13.5,45.4,10,27,1).cut(B(x,164,z-6.15,47,12,12.3))
        add('X_bearing_'+tag,shoe,'teal','x')
        add('X_spacer_'+tag,B(x,147,z-13,44,12,26,2),'rail','x')
add('X_backplate',B(0,135,120,126,12,204,3),'cap','x')
add('X_screw',X(-200,153,222,8,410),'al')
for i in pair(1):
    s=B(i*188,153.5,207,20,25,30,2).cut(X(i*188-11,153,222,15,22))
    add('X_support_'+str(i),s,'base')
    add('X_bushing_'+str(i),X(i*188-10,153,222,15,20).cut(X(i*188-11,153,222,8.2,22)),'brass')
# The shaft enters a flexible coupling on the outboard motor bracket.
add('X_nut',X(-15,153,222,14,30).cut(X(-16,153,222,8.2,32)),'brass','x')
add('X_nut_housing',B(0,153,213,30,24,18).cut(X(-16,153,222,14,32)),'teal','x')
add('X_coupler',X(210,153,222,18,23),'rail')
add('X_motor_shelf',B(222,186,197,28,26,50,2),'base')
add('X_flange',B(240,161,197,8,76,50).cut(X(235,153,222,22,10)),'teal')
add('X_motor_shaft',X(233,153,222,5,11),'rail')
for j,(p,w,c) in enumerate([(244,8,'cap'),(252,32,'black'),(284,8,'cap')]):
    add('X_motor_'+str(j),B(p+w/2,153,200.85,w,42.3,42.3,2),c)
add('X_motor_bolts',pack(head(292,153+y,222+z,5.5,2,'right') for y,z in product(pair(15.5),repeat=2)),'al')

# Z. Envelope referenced to PLLM-01-100. Carriage moves with spindle, screws rotate in place.
add('Z_base',B(0,123,120,100,12,204,2),'rail','x')
for z in [120,312]:
    block=B(0,89, z,100,56,12,3)
    add('Z_end_'+str(z),block,'cap','x')
    add('Z_end_bolts_'+str(z),pack(head(x,61,z+6,7,3,'front') for x in [-41,-22,22,41]),'al','x')
add('Z_lower_boss',C(0,91,108.5,20,11.5),'rail','x')
add('Z_rods',pack(C(x,91,132,12,180) for x in pair(35)),'al','x')
add('Z_screw',C(0,91,132,12,158),'rail','x')
add('Z_coupler',C(0,91,290,23,22),'al','x')
for x in pair(35):
    add('Z_bearings_'+str(x),pack(B(x,86,z,26,38,26,2).cut(C(x,91,z-1,12.2,28)) for z in [184,234]),'steel','z')
add('Z_nut',B(0,89,202,32,44,40,3).cut(C(0,91,201,12.2,42)),'brass','z')
add('Z_slide',B(0,61,182,100,12,80,2),'rail','z')
add('Z_adapter',B(0,50,182,100,10,80,2),'base','z')
add('Z_adapter_bolts',pack(head(x,45,z,9,4,'front') for x,z in product(pair(25),[187,257])),'al','z')
for j,(p,h,c) in enumerate([(324,10,'cap'),(334,54,'black'),(388,12,'cap')]):
    add('Z_motor_'+str(j),B(0,91,p,56.4,56.4,h,4),c,'x')
add('Z_motor_bolts',pack(head(x,91+y,400,7,2.5) for x,y in product(pair(23.57),repeat=2)),'al','x')
add('Z_connector',B(0,124,377,23,9.6,12,2),'rubber','x')
# Split D52 collar, two transverse pinch screws. Lower neck and ER11 are simplified.
collar=B(0,5,207,88,80,30,8).cut(C(0,0,206,52,32),B(0,-30,206,2,18,32))
collar=collar.cut(*[X(-46,-30,z,4.5,92) for z in [215,229]])
add('Split_clamp',collar,'teal','z')
add('Pinch_screws',pack(X(-43,-30,z,4,87).fuse(head(44,-30,z,8,4,'right')) for z in [215,229]),'dark','z')
add('Clamp_mounts',pack(head(x,-35,222,9,4,'front') for x in pair(32)),'al','z')
for i,(z,d,h,c) in enumerate([(136,16,17,'rail'),(153,26,16,'dark'),(169,52,6,'cap'),(175,52,81,'steel'),
                             (256,52,3,'cap'),(259,32,6,'dark'),(265,56,3,'teal'),(268,56,26,'base')]):
    add('Spindle_'+str(i),C(0,0,z,d,h),c,'z')
lid=C(0,0,294,56,3)
lid=lid.cut(*[C(20*math.cos(a*math.pi/9),20*math.sin(a*math.pi/9),293,4.5,5) for a in range(18)])
add('Fan_grille',lid,'dark','z')
add('ER11_nut',cq.Workplane('XY').polygon(6,19.63).extrude(14).edges('|Z').fillet(.9).val().translate((0,0,122)),'dark','z')
add('Bit_shank',C(0,0,111,3.175,11),'al','z')
add('V_tip',cq.Solid.makeCone(.05,1.5875,5,V(0,0,106)),'bit','z')
# A removable guard, kept as a separate assembly, with indicative interlock and E-stop.
add('Tray',B(30,0,-42,660,600,10,14),'base','shell')
for a,b in product(pair(1),repeat=2):
    add(f'Post_{a}_{b}',B(30+a*317,b*287,-32,26,26,536,2),'cap','shell')
for z in [-32,478]:
    add(f'Side_rails_{z}',pack(B(30+i*317,0,z,26,548,26) for i in pair(1)),'cap','shell')
    add(f'Cross_rails_{z}',pack(B(30,i*287,z,608,26,26) for i in pair(1)),'base','shell')
add('Roof',B(30,0,498,608,548,6),'panel','shell')
add('Windows',pack(B(30+i*317,0,-6,5,548,484) for i in pair(1)),'glass','shell')
add('Back',B(30,287,-6,608,6,484),'panel','shell')
add('Door',B(30,-287,-6,608,6,484),'glass','door')
add('Hinges',pack(B(-274,-302,z,40,4,52).fuse(B(-264,-295,z,18,10,52)) for z in [62,358]),'dark','shell')
add('Interlock',B(347,-306,416,24,12,54,2),'dark','shell')
add('Handle_mounts',pack(Y(278,-334,z,14,44).cut(C(278,-334,175,16,126)) for z in [184,292]),'dark','door')
add('Handle',C(278,-334,177,16,122),'teal','door')
add('Stop_box',B(395,-274,36,70,52,74,6),'gold','shell')
add('Stop_base',Y(395,-313,73,43,13),'black','shell')
add('Stop_button',Y(395,-333,73,52,20),'stop','shell')
print('Built',len(objects),'parts',flush=True)
from export import deliver
deliver(objects,palette,OUT)
