"""Pack the new R01 open assembly and its original posts into an offline viewer."""
import gzip, json, base64, io
from pathlib import Path
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
out = here / 'open'
palette, mesh = json.loads((out / 'scene.json').read_text())
raw = bytearray()
runs = []

def store(kind, material, triangles):
    v = triangles.astype(float)
    normals = np.cross(v[:,1]-v[:,0], v[:,2]-v[:,0])
    normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
    p = np.empty((len(v),3,9),'<i2')
    q = np.rint((v-[0,0,100])*100)
    assert np.abs(q).max() < 32768
    p[:,:,:3] = q
    p[:,:,3:6] = np.rint(normals[:,None]*10000)
    p[:,:,6:] = list(bytes.fromhex(palette[material][1:]))
    if runs and runs[-1][0] == kind:
        runs[-1][2] += 3*len(p)
    else:
        runs.append([kind,len(raw)//18,len(p)*3])
    raw.extend(p.tobytes())

for name,mat,g,vs,fs in mesh:
    if name in ('01_Base','02_Left','03_Right'):
        kind = name[3:]
    elif name.startswith(('Rod_M8_','Washer_M8_', 'Lock_M8_')):
        kind = 'm8'
    elif name.startswith(('Washer_M6_', 'Bolt_M6x90_', 'Barrel_M6_')):
        kind = 'm6'
    else:
        kind = 'structure' if g=='body' else 'equipment'
    store(kind,mat,np.array(vs)[np.array(fs)])
for name,dx in [('02_Left',-202),('03_Right',134)]:
    path = here.parent/'m8'/'out'/'STL'/(name+'.stl')
    tris = np.fromfile(path,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v']
    store('old'+name[3:],'bright',tris+[dx,-140,-30])

poster = io.BytesIO()
im = Image.open(out/'frame.png').convert('RGB')
im.thumbnail((1050,1050))
im.save(poster,format='JPEG',quality=90)
html = (here/'open_view.html').read_text().replace('POSTER',base64.b64encode(poster.getvalue()).decode())
html = html.replace('MESHDATA',base64.b64encode(gzip.compress(raw,compresslevel=5,mtime=0)).decode())
(out/'R01_M8.html').write_text(html.replace('RUNDATA',json.dumps(runs)))
