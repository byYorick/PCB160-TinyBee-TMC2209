# Blender -b -t 2 -P render.py -- build
import bpy, math, mathutils, sys, json
from pathlib import Path
out=Path(sys.argv[-1]).resolve()
colors,parts=json.loads((out/'scene.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.max_bounces=3;sc.cycles.use_denoising=False
sc.render.resolution_x=1056;sc.render.resolution_y=800;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.82,.9,1,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.68
mat={}
for n,v in dict(colors,floor='#e4eaee').items():
 m=bpy.data.materials.new(n);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=tuple((int(v[i:i+2],16)/255)**2.2 for i in [1,3,5])+(1,)
 bs.inputs['Metallic'].default_value=.65 if n in ['steel','rail','copper','brass','dark'] else .1
 bs.inputs['Roughness'].default_value=.35 if n not in ['teal','mount','ivory'] else .52
 mat[n]=m
objs=[]
for name,material,g,vs,fs in parts:
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
 ob=bpy.data.objects.new(name,mesh);sc.collection.objects.link(ob);ob.data.materials.append(mat[material]);objs.append((ob,g))
bpy.ops.mesh.primitive_plane_add(size=3500,location=(0,0,-7.2));bpy.context.object.data.materials.append(mat['floor'])
def point(ob,pos,aim):
 ob.location=pos;ob.rotation_euler=(mathutils.Vector(aim)-mathutils.Vector(pos)).to_track_quat('-Z','Y').to_euler()
for pos,pow,size in [((-240,-160,410),380000,280),((250,-270,290),1800000,200),((0,260,340),2350000,230)]:
 bpy.ops.object.light_add(type='AREA');o=bpy.context.object;o.data.energy=pow;o.data.size=size;point(o,pos,(0,0,20))
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=5000
for style,angle,aim,scale in [('stage',(310,-510,465),(0,8,36),438),('drive',(-285,-450,580),(0,9,24),448),('layers',(310,-510,325),(0,7,107),560)]:
 point(cam,angle,aim);cam.data.ortho_scale=scale*(1.12 if '160' in out.name else 1)
 for ob,g in objs:
  ob.hide_render=style=='drive' and g>=2
  ob.location.z=[0,0,58,98,133][g] if style=='layers' else 0
 sc.render.filepath=str(out/(style+'.png'));bpy.ops.render.render(write_still=True)
