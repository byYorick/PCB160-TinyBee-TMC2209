"""Export the open machine as portable glTF 2.0 (metres, Y up)."""
from pathlib import Path
import struct,json
import numpy as np

out=Path(__file__).resolve().parent/'out'
palette,parts=json.loads((out/'scene.json').read_text())
blob=bytearray()
doc=dict(asset=dict(version="2.0",generator="PCB160 R02"),scene=0,scenes=[dict(nodes=[])],
         nodes=[],bufferViews=[],accessors=[],materials=[],meshes=[])
for k,c in palette.items():
    col=[(int(c[i:i+2],16)/255)**2.2 for i in [0,2,4]]+[1]
    doc['materials'].append(dict(name=k,pbrMetallicRoughness=dict(baseColorFactor=col,
      metallicFactor=.55 if k in ('steel','rail','al','brass','gold','copper') else .1,roughnessFactor=.45)))
def buffer(data,tri=False,points=False):
    start=len(blob)
    blob.extend(data.astype('<u4' if tri else '<f4').tobytes())
    idx=len(doc['accessors'])
    doc['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(blob)-start,target=34963 if tri else 34962))
    record=dict(bufferView=idx,componentType=5125 if tri else 5126,count=data.size if tri else len(data),type='SCALAR' if tri else 'VEC3')
    if points:
        record.update(min=data.min(axis=0).tolist(),max=data.max(axis=0).tolist())
    doc['accessors'].append(record)
    return idx
groups={}
for n,c,g,vertices,triangles in parts:
    if g in ('shell','door'):continue
    if g not in groups:
        groups[g]=len(doc['nodes'])
        doc['scenes'][0]['nodes'].append(groups[g])
        doc['nodes'].append(dict(name=g,children=[]))
    p=np.array(vertices,dtype=np.float32)[:,[0,2,1]]*[.001,.001,-.001]
    p=p.astype('<f4')
    f=np.array(triangles,dtype=int)
    a,b,d=p[f].transpose(1,0,2)
    normal=np.cross(b-a,d-a)
    good=np.linalg.norm(normal,axis=1)>1e-15
    f=f[good]
    smooth=np.zeros_like(p)
    for ix in f.T:np.add.at(smooth,ix,normal[good])
    norms=np.linalg.norm(smooth,axis=1)
    smooth[norms==0]=[0,1,0]
    smooth/=np.linalg.norm(smooth,axis=1)[:,None]
    prim=dict(attributes=dict(POSITION=buffer(p,points=True),NORMAL=buffer(smooth)),indices=buffer(f,tri=True),material=list(palette).index(c))
    doc['nodes'][groups[g]]['children'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name=n,mesh=len(doc['meshes'])))
    doc['meshes'].append(dict(name=n,primitives=[prim]))
doc['buffers']=[dict(byteLength=len(blob))]
data=json.dumps(doc,separators=(',',':')).encode()
data+=b' '*(-len(data)%4)
file=out/'PCB160_R02.glb'
file.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(data)+len(blob),len(data),b'JSON')+data+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
print(file.name,len(doc['meshes']),'meshes',file.stat().st_size,'bytes')
