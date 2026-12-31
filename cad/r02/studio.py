"""Blender 4.3. Usage: blender -b -t 4 -P studio.py -- hero 1500 10"""
import bpy, math, mathutils, sys,json
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parent/'out'
palette,scene=json.loads((out/'scene.json').read_text())
view,width,samples=sys.argv[-3:]
w=int(width)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=int(samples)
sc.cycles.max_bounces=5
sc.cycles.use_denoising=bpy.app.version >= (5,0,0)
sc.cycles.use_adaptive_sampling=True
sc.render.resolution_x=w
sc.render.resolution_y=round(w*(.74 if view=='macro' else .86))
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.77,.86,.98,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.5
mats={}
def rgb(c):return tuple((int(c[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
for n,c in dict(palette,floor='e1e8ec',ink='edf4f4').items():
 m=bpy.data.materials.new(n);m.use_nodes=True
 bs=m.node_tree.nodes['Principled BSDF']
 bs.inputs['Base Color'].default_value=rgb(c)
 metal=n in ('steel','al','rail','gold','brass','copper','bit')
 bs.inputs['Metallic'].default_value=.78 if metal else .38 if n in ['dark','base','teal','cap'] else .03
 bs.inputs['Roughness'].default_value=.31 if metal else .38 if n!='floor' else .74
 if n=='glass':bs.inputs['Alpha'].default_value=.11
 mats[n]=m
# Detailed live tessellation and face normals directly from CAD.
def shift(g):
 if view=='exploded':
    return {'x':(0,-128,95),'z':(0,-248,95),'table':(0,-100,0),'stock':(0,-100,56),'fixed':(0,0,0)}.get(g,(0,0,0))
 return {'table':(0,-34,0),'stock':(0,-34,0),'x':(-22,0,0),'z':(-22,0,-6)}.get(g,(0,0,0))
for name,col,g,v,f in scene:
 if g in ('shell','door') and view!='guard':continue
 me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);me.materials.append(mats[col])
 ob.location=shift(g)
 if len(me.polygons)>20:
    for p in me.polygons:p.use_smooth=True
    me.set_sharp_from_angle(angle=math.radians(28))
# Additional lettering only on the presentation, no change to tool paths or STEP.
def label(s,loc,size,col='ink'):
 curve=bpy.data.curves.new('Label','FONT');curve.body=s;curve.align_x='CENTER';curve.align_y='CENTER'
 curve.size=size;curve.space_character=1.15;curve.extrude=.04
 ob=bpy.data.objects.new('mark',curve);sc.collection.objects.link(ob)
 ob.data.materials.append(mats[col]);ob.location=loc;ob.rotation_euler[0]=math.pi/2
label('PCB 160',(-143,-220.08,-8),9.5)
label('R 02',(174,-220.08,-8),7.4,'aqua')
label('ER11',Vector(shift('z'))+Vector((0,-28.1,281)),5.8)
if view=='guard':label('PCB 160   /   CNC',(-175,-300.1,491),13)
bpy.ops.mesh.primitive_plane_add(size=6500,location=(0,0,-42.1 if view=='guard' else -32.1))
bpy.context.object.data.materials.append(mats['floor'])
def aim(o,p,t):
 o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
for p,energy,wid,tint in [((-440,-350,740),6200000,500,(1,.93,.85)),((530,-410,400),4050000,420,(.82,.92,1)),((-130,510,570),7800000,360,(.85,.93,1)),((140,120,970),2600000,380,(1,1,1))]:
 bpy.ops.object.light_add(type='AREA')
 light=bpy.context.object;light.data.energy=energy;light.data.size=wid;light.data.color=tint;aim(light,p,(0,5,118))
bpy.ops.object.camera_add()
cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=6000
p,t,scale={
 'hero':((565,-980,650),(14,4,147),756),
 'macro':((-445,-640,337),(-16,2,148),302),
 'guard':((590,-1150,620),(30,0,210),1030),
 'exploded':((940,-710,600),(0,-40,200),950),
 'rear':((-620,990,770),(20,10,153),730)
}[view]
aim(cam,p,t);cam.data.ortho_scale=scale
sc.render.filepath=str(out/(view+'.png'));bpy.ops.render.render(write_still=True)
