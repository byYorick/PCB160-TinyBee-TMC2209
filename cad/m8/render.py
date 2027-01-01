"""Run blender -b -t 2 -P cad/m8/render.py. Conceptual detail overlays are view only."""
from pathlib import Path
import bpy, math, mathutils, json, os
out=Path(os.environ.get('FRAME_OUT',Path(__file__).resolve().parent/'out'))
enhanced=bool(os.getenv('R01_POST'))
mode=os.getenv('VIEW','parts')
separate=mode=='parts'
colors,parts=json.loads((out/('printed.json' if separate else 'scene.json')).read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=int(os.getenv('SAMPLES','24'));sc.cycles.max_bounces=4;sc.cycles.use_denoising=False
sc.render.resolution_x=1460;sc.render.resolution_y=1320;sc.render.resolution_percentage=int(os.getenv('RES','100'))
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.93,.96,1,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.48
if enhanced:
    sc.cycles.max_bounces=2
    sc.cycles.diffuse_bounces=1
    sc.cycles.glossy_bounces=1
    sc.cycles.sample_clamp_indirect=2
    sc.view_settings.exposure=.42
mat={}
palette=dict(colors,floor='#e5e6e5',copper='#d58b57',petg='#046864',bright='#046864',text='#b6ebd9')
if enhanced:
    palette.update(petg='#04605f',bright='#056866',floor='#f6f5f2',rail='#9eabb7',alu='#75828b',metal='#cdd3da',
                   dark='#262e38',bolt='#a2adb3',red='#d6210d',copper='#cc7a4d',trace='#613620')
for n,v in palette.items():
    m=bpy.data.materials.new(n);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=tuple((int(v[i:i+2],16)/255)**2.2 for i in [1,3,5])+(1,)
    metallic=n in ['steel','rail','copper','brass','metal','alu','bolt']
    bs.inputs['Metallic'].default_value=.74 if metallic else .05
    bs.inputs['Roughness'].default_value=.29 if metallic else .45
    mat[n]=m
def finish(ob,material,r):
    ob.data.materials.append(mat[material])
    if r:
        b=ob.modifiers.new('edge','BEVEL');b.width=r;b.segments=3;b.limit_method='ANGLE';b.angle_limit=.45;b.use_clamp_overlap=True
        ob.modifiers.new('normal','WEIGHTED_NORMAL')
def block(loc,sz,m='dark',r=.5):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    ob=bpy.context.object;ob.dimensions=sz
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    finish(ob,m,r)
    return ob
def rod(loc,d,h,mat='bolt',axis='Z',bevel=.4):
    a=math.pi/2
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=d/2,depth=h,location=loc,rotation={'X':(0,a,0),'Y':(a,0,0),'Z':(0,0,0)}[axis])
    ob=bpy.context.object
    finish(ob,mat,bevel)
    return ob
def point(ob,pos,aim):
    ob.location=pos;ob.rotation_euler=(mathutils.Vector(aim)-mathutils.Vector(pos)).to_track_quat('-Z','Y').to_euler()
frame=os.getenv('VIEW')=='frame'
for name,material,g,vs,fs in parts:
    if frame and g!='body':continue
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    ob=bpy.data.objects.new(name,mesh);sc.collection.objects.link(ob)
    finish(ob,material,1.25 if material in ['petg','bright'] else 1.8 if name=='Z_drive_upper_limit' else .55)
    if separate:
        if name.startswith('02'):ob.location=(-65,28,0)
        if name.startswith('03'):ob.location=(65,28,0)
        if name.startswith('01'):ob.location=(0,-55,0)
    if name in ['Frontplate','Z_slide','Clamp_assumed','Fan_limit','D52_assumed','Neck_limit','ER11_limit','Cutter']: ob.location.z=-6
# Stylised context for the working view only. Excluded from the STEP.
if mode=='machine':
    for z in [202,242]:
        for x in range(-162,163,25):
            rod((x,89.6,z),5,1,'dark','Y')
            rod((x,89,z),3.4,.6,'steel','Y')
    for z in [195,234]:
        for x in [-39,39]:
            rod((x,-35.5,216+(z-214)*.43),7,2,'bolt','Y')
            rod((x,-36.7,216+(z-214)*.43),3,.5,'shadow','Y')
    for z in [329,392]:block((0,59,z),(45,45,8),'shadow',1.8)
    for z in [157,161,249]:rod((0,0,z),52.5,2,'alu')
    for i in range(14):
        a=i*math.pi/7
        vent=block((math.cos(a)*19,math.sin(a)*19,291),(12,3,.7),'shadow',.25)
        vent.rotation_euler.z=a
    rod((0,0,292),23,3,'shadow')
    for z in (125,132):rod((0,0,z),24,2,'shadow')
    # Front marking on motor
    bpy.ops.object.text_add(location=(0,36.8,357),rotation=(math.pi/2,0,0))
    o=bpy.context.object;o.data.body='PCB 160';o.data.size=8;o.data.align_x='CENTER';o.data.extrude=.05
    o.data.materials.append(mat['text'])
    if enhanced:
        # View-only surface details. The PCB drawing is a sample, not a toolpath.
        def line(a,b):
            dx,dy=b[0]-a[0],b[1]-a[1]
            o=block(((a[0]+b[0])/2,(a[1]+b[1])/2,92.65),(math.hypot(dx,dy)+.3,.65,.05),'trace',0)
            o.rotation_euler.z=math.atan2(dy,dx)
        for side in (-1,1):
            for row in (-1,1):
                for i in range(9):
                    u=side*(11+i*7.65)
                    path=[(u,row*73),(u,row*(46-i)),(side*(6+i*3.8),row*(41-i*4.85)),(side*(6+i*3.8),row*(29-i*3.4))]
                    for a,b in zip(path,path[1:]):line(a,b)
                    for x,y in (path[0],path[-1]):
                        rod((x,y,92.72),4.4,.08,'trace',bevel=0)
                        rod((x,y,92.8),2.85,.08,'copper',bevel=0)
                        rod((x,y,92.85),1.25,.04,'shadow',bevel=0)
            for x in (-41,41):
                for z in (131,174,277,311):
                    rod((x,42.85,z),6.5,1.3,'bolt','Y')
                    rod((x,42.1,z),3.2,.3,'shadow','Y')
            for z in (191,253):
                rod((side*39,30.5,z-6),6,1.6,'dark','Y')
            for y in (44,74):
                rod((side*15,y,400.3),5,1.2,'bolt')
                rod((side*15,y,401),2.6,.5,'shadow')
        rod((0,59,400.4),25,1,'shadow')
        rod((0,59,401.3),13,1.5,'metal')
        for z in (194,210,234,250):
            block((0,97.86,z),(348,.35,1.35),'alu',0)
    for i in range(0 if enhanced else 13):
        for side in [-1,1]:
            x=side*(16+4.4*i)
            y=-54+i*3
            block((x,y,92.66),(.58,37,.04),'ivory',0)
            block((x,y+18.5,92.66),(9,.6,.04),'ivory',0)
            rod((x,y-19,92.68),3.3,.06,'ivory',bevel=0)
            rod((x,y-19,92.72),2,.07,'copper',bevel=0)
            block((x,40,92.66),(.7,47,.04),'ivory',0)
            rod((x,64,92.68),3.4,.06,'ivory',bevel=0)
            rod((x,64,92.72),1.8,.07,'copper',bevel=0)
    for x in [-1,1]:
        block((x*52,118,262.4),(84,1,.2),'alu',0)
bpy.ops.mesh.primitive_plane_add(size=5000,location=(0,0,-30.1 if separate else -52.1))
bpy.context.object.data.materials.append(mat['floor'])
for pos,power,size in [((-450,-360,650),3180000,360),((320,-500,470),2440000,320),((0,320,590),3800000,240)]:
    bpy.ops.object.light_add(type='AREA');o=bpy.context.object;o.data.energy=power;o.data.size=size;point(o,pos,(0,0,60))
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=5000
if separate:
    sc.render.resolution_y=1220
    point(cam,(407,-1050,610),(0,0,107));cam.data.ortho_scale=733
elif frame:
    point(cam,(440,-1000,595),(0,0,94));cam.data.ortho_scale=625
else:
    point(cam,(422,-1080,620),(0,0,158));cam.data.ortho_scale=665
if enhanced:
    if separate:
        point(cam,(715,-1050,825),(0,0,82));cam.data.ortho_scale=780
    elif frame:
        point(cam,(1140,-880,615),(0,0,108));cam.data.ortho_scale=608
        sc.render.resolution_y=1360
    else:
        point(cam,(530,-1150,646),(0,0,155));cam.data.ortho_scale=648
sc.render.filepath=str(out/(mode+'.png'))
bpy.ops.render.render(write_still=True)
