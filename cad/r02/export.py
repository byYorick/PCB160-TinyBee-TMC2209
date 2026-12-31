import cadquery as cq
import json
def deliver(objects,palette,out):
    scene=[]
    for name,(s,c,g) in objects.items():
        v,f=s.tessellate(.09,.19)
        scene.append([name,c,g,[[round(x,4) for x in p.toTuple()] for p in v],f])
    (out/'scene.json').write_text(json.dumps([palette,scene],separators=(',',':')))
    print('Meshes saved',flush=True)
    for name,(s,c,g) in objects.items():s.exportBrep(str(out/(name+'.brep')))
