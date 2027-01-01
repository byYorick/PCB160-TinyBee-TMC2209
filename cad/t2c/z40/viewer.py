"""Generate self-contained interactive viewer. Internal vertex origin shifted to Z=100 mm."""
import json, gzip, base64, io
from pathlib import Path
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
O=D/'out'
raw=bytearray();runs=[]
def add(group,mob,vs,fs,color):
    v=np.array(vs)[np.array(fs)].astype(float)
    normals=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
    p=np.empty((len(v),3,9),'<i2')
    q=np.rint((v-[0,0,100])*100)
    assert np.abs(q).max()<32768
    p[:,:,:3]=q
    p[:,:,3:6]=np.rint(normals[:,None]*10000)
    p[:,:,6:]=list(bytes.fromhex(color[1:]))
    bounds=np.array([q.min(axis=(0,1)),q.max(axis=(0,1))])/100
    if group=='tool':bounds[0,2]=-0.0
    runs.append([group,mob,len(raw)//18,len(p)*3,bounds.tolist()])
    raw.extend(p.tobytes())
palette,parts=json.loads((O/'mesh.json').read_text())
for name,m,g,mob,vs,fs in parts:add('tool' if name=='tool' else 'xnut' if name.startswith('travelnut_') else g,mob,vs,fs,palette[m])
pal,full=json.loads(gzip.decompress((O/'2040'/'scene.json.gz').read_bytes()))
for name,m,g,vs,fs in full:
    if g=='XZ' and not name.startswith('X_block'):continue
    group='machine'
    if name.startswith('YD_Nut'):group='nutY'
    elif name.startswith(('YD_','Drive_')):group='driveY'
    elif g=='Y':group='tableY'
    elif name.startswith(('Profile_','X_2040_')):group='profile'
    elif name.startswith('X_block'):group='truckX'
    elif name.startswith(('X_Tr8','X_70','X_606','X_Housing','X_Cover','X_Lid','X_Coupler','X_Shim','X_Ext','X_Elbow','X_Flange','X_NEMA','X_Pilot','X_Motor','X_Lock','X_Spacer','X_Collar')):group='driveX'
    elif name.startswith('X_'):group='portal'
    elif name.startswith(('Rail_','Y_','01_Base')):group='baseY'
    elif name.startswith(('02_Left','03_Right','Rod_M8','Lock_M8','Washer_M','Bolt_M6','Foot','Front_foot')):group='bed'
    add(group,False,vs,fs,pal[m])
buf=io.BytesIO()
pic=Image.open(O/'ybase.png').convert('RGB');pic.thumbnail((820,1120));pic.save(buf,format='JPEG',quality=90)
s=(D/'viewer.html').read_text().replace('POSTER',base64.b64encode(buf.getvalue()).decode())
s=s.replace('MESHDATA',base64.b64encode(gzip.compress(raw,compresslevel=5,mtime=0)).decode())
(O/'PCB160-Z40.html').write_text(s.replace('RUNDATA',json.dumps(runs)))
