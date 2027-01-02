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
# Screen contents illustrate a possible localised interface.
if full:
    for row in data('machine'):mesh(*row)
if mode!='parts':
    for row in data('stop'):mesh(*row)
    for row in data('controls'):
        if not full and ('Post_' in row[0] or row[0].startswith(('04_','05_','06_','07_'))):continue
        mesh(*row)
from math import radians
rot=Matrix.Rotation(radians(60),3,'X')
def pos(x,y,z):
    return rot@Vector((x,y,z))+Vector((-238,-96,84))
def block(x,y,z,a,b,c):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos(x,y,z))
    ob=bpy.context.object
    ob.dimensions=(a,b,.03)
    ob.rotation_euler=rot.to_euler()
    paint(ob,c)
font=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
def text(s,x,y,z,h,c='#e1ece9',align='CENTER'):
    bpy.ops.object.text_add(location=pos(x,y,z))
    ob=bpy.context.object
    ob.rotation_euler=rot.to_euler()
    ob.data.body=s
    ob.data.size=h
    ob.data.align_x=align
    ob.data.align_y='CENTER'
    ob.data.font=font
    paint(ob,c)
    shader=ob.data.materials[0].node_tree.nodes['Principled BSDF']
    shader.inputs['Emission Color'].default_value=shader.inputs['Base Color'].default_value
    shader.inputs['Emission Strength'].default_value=.55
for n,c,v,f in data('panel'):
    if mode=='parts':
        step=0 if n.startswith(('03','Wall','Face_insert')) else 35 if n.startswith(('01','Face','Board_insert','Lid_insert')) else 65 if n.startswith(('CYD','Touch','TFT','Electronics','USB','Board')) else 100
        delta=rot@Vector((0,0,step))
        v=[Vector(p)+delta for p in v]
    mesh(n,c,v,f)
w0=23.76+(65 if mode=='parts' else 0)
block(0,17.4,w0,57.4,8,'#093d4e')
text('PCB160',-26,17.5,w0+.05,5.1,'#e1faff','LEFT')
text('ГОТОВ',25,17.5,w0+.05,4,'#67ffd3','RIGHT')
for i,c in enumerate('XYZ'):
    y=9.6-i*8
    block(-13.5,y,w0,29,7.3,'#233c54')
    text(c,-24,y,w0+.05,5.6,'#74ede0')
    text(['35.000','18.750','2.000'][i],-.8,y,w0+.05,5.35,'#f3f8fe','RIGHT')
for x,y,t in [(15,9.5,'Y+'),(15,-6.5,'Y−'),(6,1.5,'X−'),(24,1.5,'X+'),(15,1.5,'⌂')]:
    block(x,y,w0,8,7.1,'#19777d')
    text(t,x,y,w0+.05,3.8)
for i,t in enumerate(['ПУЛЬТ','ФАЙЛЫ','МЕНЮ']):
    x=-19+i*19
    block(x,-16.2,w0,18,8,'#117379' if i==0 else '#344961')
    text(t,x,-16.2,w0+.05,3.6)
if full:eye,at,width,w,h=(-800,-1300,810),(0,14,147),724,1500,1250
elif mode=='parts':eye,at,width,w,h=(205,-430,460),(-238,-135,107),239,1390,1010
else:eye,at,width,w,h=(-507,-523,339),(-238,-23,94),310,1400,1050
sc.render.resolution_x=w
sc.render.resolution_y=h
bpy.ops.mesh.primitive_plane_add(size=9000,location=(0,0,-52.1))
paint(bpy.context.object,'#e3eaed')
def aim(obj,loc):
    obj.location=loc
    z=(Vector(loc)-Vector(at)).normalized()
    x=Vector((0,0,1)).cross(z).normalized()
    obj.rotation_euler=Matrix((x,z.cross(x),z)).transposed().to_euler()
for location,power,size in [((-650,-410,690),2750000,420),((430,-520,490),2150000,340),((120,390,720),3500000,310)]:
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
aim(cam,eye)
cam.data.ortho_scale=width
sc.render.filepath=str(D/(mode+'.png'))
bpy.ops.render.render(write_still=True)
