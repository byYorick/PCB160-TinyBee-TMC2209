"""Blender 4.3 illustration. Run build.py first. Labels and contact pins are cosmetic."""
from pathlib import Path
import bpy, os, gzip, json
from mathutils import Vector, Matrix
D=Path(__file__).resolve().parent/'out'
mode=os.getenv('VIEW','installed')
full=mode=='installed'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=int(os.getenv('SAMPLES','12'))
sc.cycles.max_bounces=3
sc.cycles.diffuse_bounces=2
sc.cycles.sample_clamp_indirect=1.6
sc.cycles.use_denoising=False
sc.render.resolution_percentage=int(os.getenv('RES','100'))
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.5
sc.world=bpy.data.worlds.new('Studio')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.94,.97,1,1)
bg.inputs[1].default_value=.55
mat={}
def paint(ob,v):
    if v not in mat:
        m=bpy.data.materials.new(v)
        m.use_nodes=True
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=tuple((int(v[i:i+2],16)/255)**2.2 for i in [1,3,5])+(1,)
        metal=v.lower() in ['#bbc8cc','#a9b5c2','#c9d0d6','#cc923f','#849baa','#9baaba','#c67c52','#c4ccd1']
        bs.inputs['Metallic'].default_value=.69 if metal else .06
        bs.inputs['Roughness'].default_value=.28 if metal else .45
        mat[v]=m
    ob.data.materials.append(mat[v])
def mesh(n,c,v,f):
    data=bpy.data.meshes.new(n)
    data.from_pydata(v,[],f)
    data.update()
    ob=bpy.data.objects.new(n,data)
    sc.collection.objects.link(ob)
    paint(ob,c)
def data(name):
    with gzip.open(D/(name+'.json.gz')) as f:return json.load(f)
def to_world(u,v,w):return (-206-w,110-u,20+v)
if full or mode=='mount':
    for n,c,v,f in data('machine'):
        if full:mesh(n,c,v,f)
        elif n=='02_Left':mesh(n,'#396168',[(110-y,z-20,-206-x) for x,y,z in v],f)
for n,c,v,f in data('case'):
    if mode=='closed' and ('Post_' in n or n.startswith(('04_','05_','06_','07_'))):continue
    if mode=='mount' and not ('Post_' in n or n.startswith(('04_','05_','06_','07_'))):continue
    if mode=='inside' and n.startswith(('02_','03_','Lid_','Fan_','Filter_')):continue
    if full:v=[to_world(*p) for p in v]
    if mode=='mount' and n.startswith(('04_','05_')):c='#fda73c'
    mesh(n,c,v,f)
def text(s,x,y,z,h,c='#e1ece9'):
    bpy.ops.object.text_add(location=(x,y,z))
    ob=bpy.context.object
    ob.data.body=s
    ob.data.size=h
    ob.data.align_x='CENTER'
    ob.data.align_y='CENTER'
    ob.data.font=font
    paint(ob,c)
def block(x,y,z,a,b,h,c):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    o=bpy.context.object
    o.dimensions=(a,b,h)
    paint(o,c)
font=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
if mode=='inside':
    text('MKS  TinyBee   V1.0',73,66,13.65,4.7)
    text('ESP32',101.5,27,17.65,3,'#334251')
    text('USB-C',51.7,25,13.7,2.7)
    text('SD',79,31,13.7,2.7)
    for i in range(5):
        x=36.3+21.35*i
        text(['X','Y','Z','E0','E1'][i],x,71,13.7,3)
        for j in range(8):
            for k in (-1,1):
                block(x-8.3+2.35*j,82+6.85*k,23.5 if i<3 else 21.7,1,1,.6 if i<3 else .3,'#c49b4d')
    for i in range(8):
        x=37.3+11.85*i
        block(x,94.7,23.65,8.8,4.8,.15,'#15202b')
        for k in range(4):block(x-3.42+2.28*k,94.7,24,.75,.75,.8,'#cc923f')
    for i in range(7):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=2,depth=.4,location=(30,25+6*i,28.7))
        paint(bpy.context.object,'#bbc8cc')
        block(30,25+6*i,28.93,3,.6,.1,'#233546')
    for i in range(9):
        for j in range(2):block(58+i*2.35,40+2.35*j,14.4,1.1,1.1,1.65,'#cc923f')
if mode=='closed':
    text('PCB160',125,50,67.05,12.5)
    text('C O N T R O L    /    R 0 1',125,40,67.05,3.8,'#8bd4cd')
    text('USB-C',51.7,9,67.05,3.4)
    text('SD',78.9,9,67.05,3.4)
if full:pos,at,width,w,h=(-1100,-1140,770),(0,14,147),738,1400,1210
elif mode=='inside':pos,at,width,w,h=(54,20,530),(85,64,28),213,1350,1000
elif mode=='mount':pos,at,width,w,h=(419,-65,650),(95,63,-29),294,1350,1000
else:pos,at,width,w,h=(313,-171,475),(85,64,32),255,1350,1000
sc.render.resolution_x=w
sc.render.resolution_y=h
bpy.ops.mesh.primitive_plane_add(size=9000,location=(0,0,-52.1 if full else -85))
paint(bpy.context.object,'#e3eaed')
def aim(obj,loc):
    obj.location=loc
    z=(Vector(loc)-Vector(at)).normalized()
    x=Vector((0,0,1) if full else (0,1,0)).cross(z).normalized()
    obj.rotation_euler=Matrix((x,z.cross(x),z)).transposed().to_euler()
for location,power,size in [((-410,-410,690),3000000,420),((430,-520,490),2150000,340),((120,390,720),3500000,310)]:
    bpy.ops.object.light_add(type='AREA')
    o=bpy.context.object
    o.data.energy=power
    o.data.size=size
    aim(o,location)
bpy.ops.object.camera_add()
cam=bpy.context.object
sc.camera=cam
cam.data.type='ORTHO'
cam.data.clip_end=6500
aim(cam,pos)
cam.data.ortho_scale=width
sc.render.filepath=str(D/(mode+'.png'))
bpy.ops.render.render(write_still=True)
