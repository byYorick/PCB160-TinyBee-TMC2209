# blender -b -t 4 -P cad/preview.py -- cad
import bpy, math, mathutils, sys, json
from pathlib import Path
out=Path(sys.argv[-1]).resolve()
colors,parts=json.loads((out/'scene.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=20;sc.cycles.max_bounces=3;sc.cycles.use_denoising=False
sc.render.resolution_x=1180;sc.render.resolution_y=1120;sc.render.resolution_percentage=100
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
bpy.ops.mesh.primitive_plane_add(size=3500,location=(0,0,-16.2));bpy.context.object.data.materials.append(mat['floor'])
def point(ob,pos,aim):
 ob.location=pos;ob.rotation_euler=(mathutils.Vector(aim)-mathutils.Vector(pos)).to_track_quat('-Z','Y').to_euler()
for pos,pow,size in [((-240,-160,590),1950000,280),((250,-270,470),3200000,200),((0,260,520),3000000,230)]:
 bpy.ops.object.light_add(type='AREA');o=bpy.context.object;o.data.energy=pow;o.data.size=size;point(o,pos,(0,0,20))
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=5000
point(cam,(500,-850,610),(0,14,148))
cam.data.ortho_scale=706
sc.render.filepath=str(out/'layout.png')
bpy.ops.render.render(write_still=True)
