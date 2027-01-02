"""Check actual screw tips against assembled STEP. All lengths exclude the head."""
import csv,gzip,json
from collections import Counter
import numpy as np
from axis import b,O,cyl
# Fasteners.csv order, with independent mappings for diameters and directions.
patterns=[
('X_PlateBolt_',3,'+y'),('Y_TopBolt_',3,'-z'),('Y_PadBolt_',5,'+z'),('X_ExtBolt_',5,'-y'),
('X_CoverBolt_',3,'*x'),('X_HousingBolt_',3,'-y'),('X_MotorBolt_',3,'+x'),('X_ElbowBolt_',4,'-y'),
('X_M3_',3,'+y'),('X_LowM5_',5,'-y'),('X_EndM5_',5,'-y'),('X_FootM5_',5,'+z'),
('X_bolt_',6,'-z'),('Y_M3_',3,'-z'),('Rail_bolt_',5,'+z'),('M3_carriages',3,'-z'),
('YD_NutBolt_',4,'-z'),('M4_pad',4,'-z'),('YD_CapBolt_',3,'*y'),('YD_MotorBolt_',3,'+y'),
('YD_LinkBolt_',5,'-y'),('YD_Anchor_',5,'-z'),('Bolt_M6x90_',6,'*x'),
('X_M3x',3,'+y'),('bar_M',3,'+y'),('rail_M',3,'+y'),('truck_M',3,'+y'),('lid_M',3,'-z'),
('motor_M',3,'+z'),('nut_M',4,'+y'),('stop_M',4,'-y'),('support_M',4,'-y'),('bridge_M',4,'-z'),
('mount_M',5,'+y'),('cap_M',5,'+y'),('tie_M',4,'-y'),('travelnut_',4,'+y')]
trim={'X_M3x':.2,'M3_carriages':.3,'truck_M':.2}
def bounds(shape):
    bb=shape.bounding_box()
    return np.array([list(bb.min),list(bb.max)])
def scan():
    model=b.import_step(O/'PCB160_R01_Z40.step')
    objects={q.label:q for q in model.children}
    assert len(objects)==len(model.children)
    bb={k:bounds(q) for k,q in objects.items()}
    keys=list(bb); boxes=np.array(list(bb.values()))
    with (O/'Fasteners.csv').open(encoding='utf-8-sig') as f: spec=list(csv.reader(f,delimiter=';'))[1:]
    assert len(spec)==len(patterns)
    groups={n:g for n,m,g,vs,fs in json.loads(gzip.decompress((O/'2040'/'scene.json.gz').read_bytes()))[1]}
    with (O/'parts.csv').open(encoding='utf-8-sig') as f:
        zparts={r['name']:int(r['moving']) for r in csv.DictReader(f,delimiter=';')}
    def travel(n):
        if n in zparts:return [90,0,20*zparts[n]]
        if n.startswith('X_block_'):return [90,0,0]
        if groups[n]=='Y':return [0,90,0]
        return [0,0,0]
    stroke=np.array([travel(n) for n in keys])
    def check_sweep(name,pb):
        relative=np.abs(stroke-np.array(travel(name)))
        mask=np.any(relative>0,axis=1)
        hits=np.all(np.minimum(pb[1],boxes[:,1]+relative)-np.maximum(pb[0],boxes[:,0]-relative)>1e-6,axis=1)
        assert not np.any(mask&hits),(name,'moving obstacles',[keys[j] for j in np.flatnonzero(mask&hits)])
    results=[];extensions=[]
    def candidates(t):
        return np.flatnonzero(np.all(np.minimum(t[1],boxes[:,1])-np.maximum(t[0],boxes[:,0])>1e-6,axis=1))
    for (prefix,d,axis),row in zip(patterns,spec):
        length=int(row[4].split('×')[1]); length=round(length-trim.get(prefix,0),2); height=2.75 if row[3]=='ISO 7380-1' else d
        assert row[4].startswith('M%d×'%d)
        count=0;limits=Counter()
        for name,obj in objects.items():
            if not name.startswith(prefix):continue
            for index,bolt in enumerate(obj.solids()):
                count+=1
                k='xyz'.index(axis[-1])
                B=bounds(bolt);a=B.mean(axis=0)
                sign=(1 if axis[0]=='+' else -1) if axis[0]!='*' else (1 if a[k]<0 else -1)
                assert abs(B[1,k]-B[0,k]-length-height)<1e-4,(name,B,length)
                a[k]=B[int(sign>0),k]; v=np.eye(3)[k]*sign
                # Radius at nominal thread crest, 0.001 diameter relief avoids coincident tapped faces.
                depth=3.
                probe=cyl(axis[-1],*(a+v*(depth/2)),d-.001,depth)
                pb=bounds(probe)
                # Check extra length against moving assemblies as well as static nominal pose.
                check_sweep(name,pb)
                gap=depth;hit=''
                for j in candidates(pb):
                    other=keys[j]
                    if other==name:continue
                    common=probe&objects[other]
                    if common is None:continue
                    for part in common.solids():
                        if part.volume<1e-8:continue
                        near=sign*(bounds(part)[int(sign<0),k]-a[k])
                        if near<gap:gap=near;hit=other
                gap=round(float(gap),4)
                limits[(gap,hit.split('_')[0])]+=1
                results.append([prefix,name,index+1,*np.round(a,3),length,gap,hit])
                extensions.append((pb,probe))
        assert count==int(row[2]),(prefix,count,row[2])
        print(prefix,count,dict(limits),flush=True)
    assert len(results)==sum(int(r[2]) for r in spec)==355
    # Simultaneous extension: check for crossing and opposing screws.
    boxes=np.array([p[0] for p in extensions])
    for i,(pb,probe) in enumerate(extensions):
        for j in candidates(pb):
            if j<=i:continue
            common=probe&extensions[j][1]
            if common is not None and sum(q.volume for q in common.solids())>1e-8:
                raise ValueError(('two tips',results[i],results[j]))
    print('All 355 directions verified. No crossing extra tips or moving obstacles.')
    for part,shaft,ax in [('X_Tr8','X_MotorShaft',0),('YD_Tr8','YD_Shaft',1),('TR8x2','drive_shaft',2)]:
        room=bb[shaft][0,ax]-bb[part][1,ax]
        assert abs(room-3)<1e-4
        print(part,'drive end vs motor shaft, nominal and +1/+2 mm:',round(room,3),round(room-1,3),round(room-2,3))
    assert abs(objects['YD_Tr8'].distance_to(objects['YD_FrontCap'])-3)<1e-4
    for part,k,dia in [('X_Tr8',0,6),('YD_Tr8',1,6),('TR8x2',2,8)]:
        tip=bb[part].mean(axis=0)
        tip[k]=bb[part][0,k]-1.25
        probe=cyl('xyz'[k],*tip,dia-.001,2.5)
        size=bounds(probe)
        for n,o in objects.items():
            if n==part or not np.all(np.minimum(size[1],bb[n][1])-np.maximum(size[0],bb[n][0])>1e-6):continue
            # Nominal clearance at the unsupported end plus 2.5 mm.
            q=probe&o
            assert q is None or sum(s.volume for s in q.solids())<1e-7,(part,n)
        print(part,'free end +2.5 mm passed at nominal position')
    return spec,results
if __name__=='__main__':
    spec,results=scan()
    with (O/'tips.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,delimiter=';',lineterminator='\n').writerows(results)
