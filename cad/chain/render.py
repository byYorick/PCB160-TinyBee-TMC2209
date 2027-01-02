"""Blender 4.3 illustration. Run build.py first. Labels and contact pins are cosmetic."""
from pathlib import Path
import bpy, os, gzip, json
from mathutils import Vector, Matrix
D=Path(__file__).resolve().parent/'out'
mode=os.getenv('VIEW','installed')
full=True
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

q=int(os.getenv("XPOSE","0"))
def data(name):
    folder=D if name.startswith('route') or name in ('motion','replaced','z40') else D.parent.parent/'cyd/out'
    with gzip.open(folder/(name+'.json.gz')) as f:return json.load(f)
if mode=='plate':
    # Identical orientations. Left: raw A01, right: the two square bars with guides.
    for n,c,v,f in data('z40'):
        if n=='A01':
            mesh(n+' bare','#a9b5c2',[(x-73,y-29,z) for x,y,z in v],f)
            c='#a9b5c2'
        elif n.startswith('A02'):c='#087572'
        elif n.startswith('MGN12_'):c='#c9d0d6'
        elif n.startswith(('tie_M4','rail_M3')):c='#c67c52'
        elif n=='A10':c='#087572'
        elif n.startswith('Lower_'):c='#53636e'
        else:continue
        mesh(n,c,[(x+73,y+29,z) for x,y,z in v],f)
elif mode=='z40':
    import csv
    moving={r['name'] for r in csv.DictReader((D.parent.parent/'t2c/z40/out/parts.csv').open(encoding='utf-8-sig'),delimiter=';') if int(r['moving'])}
    original={n:c for n,c,v,f in data('machine')}
    for n,c,v,f in data('z40'):
        col=original.get(n,c)
        if n.startswith(('A09','A10')):col='#43a399'
        if n in ('A02L','A02R'):col='#7a8a9b'
        if n.startswith(('rail_M3','tie_M4','bridge_M5')):col='#c67c52'
        for off in (-125,125):
            if off>0 and n in moving and n!='N01':continue
            mesh(n+str(off),col,[(x+off,y+off*.45,z) for x,y,z in v],f)
else:
    moving=set(data('motion'))
    replaced=set(data('replaced'))
    for n,c,v,f in data('machine'):
        if n in replaced:continue
        if n in moving and q:v=[(x+q,y,z) for x,y,z in v]
        mesh(n,c,v,f)
    for row in data('stop')+data('controls'):mesh(*row)
    for row in data('route'+(str(q) if q else '')):mesh(*row)
    # Display side straps on the purchased link envelope. Illustrative details only.
    from math import atan2,hypot,sin,cos,pi
    def pivot(s):
        b=(340-pi*50+40+q)/2
        if s<b:return s,325
        if s>b+pi*50:return 40+q+340-s,425
        a=(s-b)/50
        return b+50*sin(a),375-50*cos(a)
    def detail(x,y,z,l,w,h,ang,col):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
        ob=bpy.context.object
        ob.scale=(l,w,h)
        ob.rotation_euler[1]=-ang
        paint(ob,col)
    points=[(-4,325)]+[pivot(i*20+10) for i in range(17)]+[(q+36,425)]
    for i,((x,z),(u,v)) in enumerate(zip(points,points[1:])):
        for sign in (-1,1):
            m=139+sign*20.32
            detail((x+u)/2,m,(z+v)/2,hypot(x-u,z-v)-4,.61,10,atan2(v-z,u-x),'#37465a' if i%2 else '#314052')
    for x,z in points:
        for side in (-1,1):
            y=139+side*20.4
            bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=5.1,depth=.68,location=(x,y,z),rotation=(pi/2,0,0))
            paint(bpy.context.object,'#37465a')
            bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=2.6,depth=.83,location=(x,y,z),rotation=(pi/2,0,0))
            paint(bpy.context.object,'#18212b')
    for x,z in [(-8,315),(32+q,415)]:
        for y in [120,158]:detail(x,y,z+7,16,2,12,0,'#243444')
        detail(x,139,z+14,11,40,1.3,0,'#202d3f')
    for x in (-136,-55):
        detail(x,139.5,328.5,3.8,40,.9,0,'#152332')
        for y in [119.6,159.4]:detail(x,y,323,3.8,.85,11,0,'#152332')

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
    for row in data('panel'):mesh(*row)
    w0=23.76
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

if mode=='installed':eye,at,width,w,h=(-770,-1350,910),(0,14,185),786,1500,1300
elif mode=='plate':eye,at,width,w,h=(405,-930,485),(0,69,235),347,1500,1140
elif mode=='z40':eye,at,width,w,h=(455,-940,538),(0,58,254),562,1600,1160
elif mode=='top':eye,at,width,w,h=(-420,-800,820),(-3,75,325),576,1500,1020
else:eye,at,width,w,h=(405,1020,678),(-8,110,324),569,1500,1000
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
