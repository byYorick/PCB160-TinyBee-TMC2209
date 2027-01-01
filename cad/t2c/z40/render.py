"""Blender 4.3 offline illustration from exact CAD meshes. Cosmetic details stay out of STEP."""
import bpy, json, os, math
from mathutils import Vector
from pathlib import Path
import gzip
from math import sin,cos,pi
D=Path(__file__).resolve().parent
O=D/'out'
mode=os.getenv('VIEW','z')
yview=mode in ('ydrive','ybase','ymount')
detail=mode=='xdrive'; rear=mode=='rear'; portal=yview or mode in ('profiles','rear','xdrive'); full=yview or mode in ('full','profiles','rear','xdrive'); explode=mode=='exploded'; drive=mode=='drive'
palette,parts=json.loads((O/'mesh.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=int(os.getenv('SAMPLES','20'));sc.cycles.max_bounces=2
sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=1;sc.cycles.sample_clamp_indirect=1.6
sc.cycles.use_denoising=False
sc.render.resolution_percentage=int(os.getenv('RES','100'))
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.5
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.94,.97,1,1);bg.inputs[1].default_value=.55
mat={}
old,context=json.loads(gzip.decompress((O/'2040'/'scene.json.gz').read_bytes()))
old.update(petg='#086863',bright='#086863',red='#d52d12',copper='#c38149')
for name,v in {**old,**palette,'floor':'#e9edef','ink':'#e1fff6','bronze':'#87471d'}.items():
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=tuple((int(v[i:i+2],16)/255)**2.2 for i in [1,3,5])+(1,)
    metal=name in ['alu','edge','rail','silver','gold','bit','steel','bolt','metal','copper','brass','washer']
    bs.inputs['Metallic'].default_value=.73 if metal else .12
    bs.inputs['Roughness'].default_value=.28 if metal else .41
    mat[name]=m
shifts={'xnut':(0,244,0),'back':(0,215,0),'bars':(0,138,0),'rails':(0,88,0),'trucks':(0,37,0),'nut':(0,-38,0),
        'stops':(0,0,0),'bearing':(0,0,0),'screw':(0,0,0),'drive':(0,0,12),'bridge':(0,0,28),
        'motor':(0,0,48),'slide':(0,-85,0),'saddle':(0,-144,0),'spindle':(0,-205,0),'cap':(0,-280,0)}
def offset(g,mob=False):
    return Vector(shifts[g] if explode else (0,0,-13.4 if full and mob else 0))
def mesh(name,vs,fs,m,bev=0,loc=(0,0,0)):
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
    ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob)
    ob.location=loc
    data.materials.append(mat[m])
    if bev:
        mod=ob.modifiers.new('Edges','BEVEL');mod.width=bev;mod.segments=3;mod.limit_method='ANGLE';mod.angle_limit=.49
        ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return ob
def rod(loc,d,h,m,axis='z',count=48):
    vs=[(cos(2*pi*i/count)*d/2,sin(2*pi*i/count)*d/2,t*h/2) for t in [-1,1] for i in range(count)]
    faces=[list(reversed(range(count))),list(range(count,count*2))]
    faces.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
    ob=mesh(m,vs,faces,m,0,loc)
    ob.rotation_euler={'x':(0,pi/2,0),'y':(pi/2,0,0),'z':(0,0,0)}[axis]
    return ob
def bar(loc,d,m,rot=0):
    a,e,h=[i/2 for i in d]
    vs=[(x,y,z) for z in [-h,h] for x,y in [(-a,-e),(a,-e),(a,e),(-a,e)]]
    ob=mesh(m,vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,0,loc)
    ob.rotation_euler.z=rot
    return ob
def label(t,loc,size):
    tx=bpy.data.curves.new('Mark','FONT');tx.body=t;tx.size=size;tx.align_x='CENTER';tx.align_y='CENTER'
    ob=bpy.data.objects.new('Mark',tx);sc.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler.x=pi/2;tx.materials.append(mat['ink'])
def yscrew():
    # Nominal Tr8x2 profile for illustration only. The STEP uses a pitch envelope.
    rod((0,-131,43),6,12,'steel','y')
    rod((0,130.5,43),6,23,'steel','y')
    rod((0,152.5,43),5,21,'steel','y')
    rod((0,-3,43),5.65,244,'edge','y')
    rod((0,117,43),8,4,'steel','y')
    vs=[];fs=[]
    for i in range(119*40+1):
        a=2*pi*i/40
        for r,off in [(2.8,-.72),(4,-.38),(4,.38),(2.8,.72)]:
            vs.append((r*cos(a),-124+i/20+off,43-r*sin(a)))
        for j in range(3):
            k=i*4+j
            if i:fs.append((k-4,k,k+1,k-3))
    mesh('Tr8x2',vs,fs,'steel')
if full:
    for name,m,g,vs,fs in context:
        if yview:
            if not name.startswith(('YD_','Drive_')) and not (mode=='ybase' and name.startswith(('Rail_','Profile_','Y_','01_Base'))):continue
            if mode=='ymount' and name.startswith(('YD_Front','YD_Nut','Drive_','YD_Anchor_Front')):continue
        if name=='YD_Tr8' and not rear and not detail:
            yscrew()
            continue
        if detail and not name.startswith(('X_Tr8','X_70','X_606','X_Housing','X_Cover','X_Lid','X_Coupler','X_Shim','X_Ext','X_Elbow','X_Flange','X_NEMA','X_Pilot','X_Motor','X_Lock','X_Spacer','X_Collar','X_Cheek_1')):continue
        if rear and not (name.startswith('X_') and not name.startswith('X_block')):continue
        if portal and not yview and not (name.startswith(('YD_','Drive_','X_','Profile_','Rail_','Y_','01_Base','02_Left','03_Right','Rod_M8','Lock_M8','Washer_M','Bolt_M6','Foot','Front_foot')) and not name.startswith('X_block')):continue
        if g=='XZ' and not name.startswith('X_block'):continue
        mesh(name,vs,fs,m,.6 if m in ('petg','bright') else .28)
    for s in (() if portal else (-1,1)):
        for j in (-1,1):
            for i in range(8):
                x=s*(16+7*i)
                y=j*(44-2*i)
                bar((x,(j*73+y)/2,92.63),(.64,abs(y-j*73),.04),'bronze')
                bar((x-s*9,y-j*9,92.63),(26,.64,.04),'bronze',s*j*pi/4)
                for xx,yy in ((x,j*73),(x-s*18,y-j*18)):
                    rod((xx,yy,92.68),4,.07,'bronze')
                    rod((xx,yy,92.76),2.6,.06,'copper')
for name,m,g,mob,vs,fs in parts:
    if yview:continue
    if portal and name!='XN' and not name.startswith('travelnut_'):continue
    if drive and g in ('spindle','cap','saddle','slide'):continue
    disp=offset(g,mob)
    mesh(name,vs,fs,m,.32 if name.startswith('A') else .19,disp)
if not portal:
    # Visual hints for bearings, seal faces, threads and ventilated caps.
    for x in (-32,32):
        for h in (196,248):
            for side in (-1,1):
                bar(Vector((x,44.45,h+side*20.8))+offset('trucks',True),(26,5.25,2.4),'seal')
    for i in range(61):
        rod((0,59,160+i*2),8.06,.55,'edge')
    for i in range(5):rod(Vector((0,59,320+2*i))+offset('drive'),19.12,.7,'black')
    mot=offset('motor')
    for h in (352,384):bar(mot+Vector((0,59,h)),(42.4,42.4,6),'edge')
    for h in (391,409):rod(mot+Vector((0,59,h)),40.2,1.3,'edge')
    rod(mot+Vector((0,59,412.3)),25,.6,'dark')
    label('Z  /  40',mot+Vector((0,37.76,368)),5.9)
    if not drive:
        sp=offset('spindle',True)
        for h,d,t,m in [(126,19.2,1.8,'black'),(133,19.2,1.6,'black'),(145,26.2,1.6,'dark'),(164,26.2,2,'alu'),(174,52.4,2,'edge'),(178,52.4,1,'edge'),(255,52.3,1.3,'edge'),(262,56.2,1.7,'black'),(294,56.2,2,'black'),(297.6,22,1.2,'edge')]:
            rod(sp+Vector((0,0,h)),d,t,m)
        for i in range(16):
            a=i*pi/8
            bar(sp+Vector((cos(a)*19,sin(a)*19,297.16)),(13,3,.32),'black',a)
            bar(sp+Vector((cos(a)*27.96,sin(a)*27.96,279)),(.3,3,20),'black',a)
        label('P C B   1 6 0',offset('cap',True)+Vector((0,-30.08,215)),6.8)
def orient(obj,loc,at):
    obj.location=loc;obj.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
at=(0,35,255)
if mode=='ydrive':pos,at,width,w,h=(970,-405,660),(0,48,27),448,1850,1030
elif mode=='ymount':pos,at,width,w,h=(735,-370,690),(0,166,35),198,1470,1070
elif mode=='ybase':pos,at,width,w,h=(830,-620,890),(0,23,15),515,1470,1120
elif detail:pos,at,width,w,h=(-220,-830,680),(212,117,247),226,1550,1090
elif rear:pos,at,width,w,h=(455,1200,515),(45,118,245),550,1540,730
elif portal:pos,at,width,w,h=(635,-1060,730),(30,0,120),650,1340,1050
elif full:pos,at,width,w,h=(505,-1150,660),(30,0,157),680,1280,1190
elif explode:pos,at,width,w,h=(1250,-560,575),(0,-7,268),706,1780,1150
elif drive:pos,at,width,w,h=(395,-1180,515),(0,58,266),235,940,1330
else:pos,at,width,w,h=(820,-1160,658),(0,32,258),239,1010,1480
sc.render.resolution_x=w;sc.render.resolution_y=h
bpy.ops.mesh.primitive_plane_add(size=9000,location=(0,0,-52.1 if full else 64))
bpy.context.object.data.materials.append(mat['floor'])
for location,power,size in [((-410,-410,690),3000000,420),((430,-520,490),2150000,340),((120,390,720),3500000,310)]:
    bpy.ops.object.light_add(type='AREA');o=bpy.context.object;o.data.energy=power;o.data.size=size;orient(o,location,at)
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=6500
orient(cam,pos,at);cam.data.ortho_scale=width*max(1,h/w)
sc.render.filepath=str(O/(mode+'.png'))
bpy.ops.render.render(write_still=True)
