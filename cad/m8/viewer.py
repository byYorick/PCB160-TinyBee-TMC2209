"""Build a standalone offline viewer from the tessellation of the exported design."""
from pathlib import Path
import base64,json,numpy as np
out=Path(__file__).resolve().parent/'out'
palette,mesh=json.loads((out/'scene.json').read_text())
groups=[[],[],[]]
ids=[]
fasteners=[]
for name,material,group,vs,fs in mesh:
    n=0 if group=='body' and material in ('petg','bright') else 1 if group=='body' else 2
    if n==0:ids.append(name)
    c=np.array([int(palette[material][i:i+2],16) for i in (1,3,5)])
    tri=np.array(vs)[np.array(fs)]
    norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-10)
    arr=np.empty((len(tri),3,9),dtype='<i2')
    arr[:,:,:3]=np.rint(100*tri)
    arr[:,:,2]=np.rint(100*(tri[:,:,2]-100))
    arr[:,:,3:6]=np.rint(norm[:,None]*10000)
    arr[:,:,6:]=c
    if name.startswith(('Rod_M8_', 'Washer_M8_', 'Lock_M8_', 'Washer_M6_', 'Bolt_M6x90_', 'Barrel_M6_')):
        assert n==1
        fasteners.append([sum(3*len(m) for m in groups[1]),3*len(arr),8 if 'M8' in name else 6])
    groups[n].append(arr)
data=[np.concatenate(g).tobytes() for g in groups]
counts=list(np.cumsum([len(d)//18 for d in data]).astype(int))
assert ids==['01_Base','02_Left','03_Right']
lengths=[len(a)*3 for a in groups[0]]
assert sum(lengths)==counts[0]
template=Path(__file__).with_name('viewer.html').read_text()
(out/'R01_M8.html').write_text(template.replace('TIE_RANGES',json.dumps(fasteners)).replace('PRINT_LENGTHS',str(lengths)).replace('COUNT_DATA',str([int(i) for i in counts])).replace('MESH_DATA',base64.b64encode(b''.join(data)).decode()))
