"""PCB160 R01 open. Millimetres, assembly coordinates. Supplier parts are envelopes."""
from pathlib import Path
import math, json, csv, io, time
import build123d as b
from cad import model
D=Path(__file__).resolve().parent
O=D/'out'
C={'alu':'#bdc9d1','edge':'#758797','rail':'#8797a2','dark':'#293748','black':'#14222b',
   'green':'#067872','blue':'#145580','gold':'#dc9432','silver':'#e3eaed','seal':'#c2462a','bit':'#bb7731'}
P={}; H=[]; custom=[]
def block(x,y,z,w,d,h,r=0,axis=b.Axis.Z):
    ob=b.Pos(x,y,z)*b.Box(w,d,h)
    return b.fillet(ob.edges().filter_by(axis),r) if r else ob
def cyl(a,x,y,z,d,l):
    rot={'x':(0,90,0),'y':(-90,0,0),'z':(0,0,0)}[a]
    return b.Pos(x,y,z)*b.Cylinder(d/2,l,rotation=rot)
def z(x,y,a,e,d):return cyl('z',x,y,(a+e)/2,d,e-a)
def put(name,obj,mat,grp,moving=False,made=False):
    assert name not in P and obj.is_valid and len(obj.solids())==1,name
    ob=obj.solids()[0]
    ob.label=name;ob.color=C[mat]
    P[name]=(ob,mat,grp,moving)
    if made:custom.append(name)
def hole(name,axis,u,v,start,end,d,kind,seat=None):
    """u,v = X,Z for holes along Y, X,Y for holes along Z. Thread represented at major diameter."""
    H.append([name,axis,u,v,start,end,d,kind,*(seat or ('','',''))])
    def drill(lo,hi,diam):
        mid=(lo+hi)/2
        return cyl(axis,u,mid if axis=='y' else v,v if axis=='y' else mid,diam,abs(hi-lo))
    tool=drill(start,end,d)
    if seat:tool=tool.fuse(drill(*seat))
    return tool
def screw(prefix,axis,u,v,under,sgn,d,L,grp,moving=False):
    # under = bearing face of head, sgn = direction from head to tip
    HD={3:5.5,4:7.,5:8.5}[d]
    key={3:2.5,4:3.,5:4.}[d]
    def loc(a):return (u,a,v) if axis=='y' else (u,v,a)
    # Keep purchase sizes in labels, finish the carriage screws to 3 mm engagement.
    fitted=L-.2 if prefix in ('X','truck') else L
    tip=under+sgn*fitted; outer=under-sgn*d
    head=cyl(axis,*loc((outer+under)/2),HD,d)
    rod=cyl(axis,*loc((tip+under)/2),d-.06,fitted)
    socket=b.extrude(b.RegularPolygon(key/math.sqrt(3),6),amount=d*.56,both=True)
    if axis=='y':socket=b.Rot(-90,0,0)*socket
    head=head-b.Pos(*loc(outer))*socket
    put(f'{prefix}_M{d}x{L}_{len(P):03d}',head.fuse(rod),'dark',grp,moving)
def ring(a,e,od,id):
    return z(0,59,a,e,od)-z(0,59,a-1,e+1,id)
SLOT=[(-3,1),(3,1),(3,-2.2),(5,-2.2),(5,-4),(2,-7.8),(-2,-7.8),(-5,-4),(-5,-2.2),(-3,-2.2)]
def z2040(xc,z0,length):
    """Slot-6 2040 standing on end. 40 mm along X, 20 mm along Y, length along Z."""
    zc=z0+length/2
    part=block(xc,65,zc,40,20,length)
    def cut(pts):
        return b.Pos(0,0,zc)*b.extrude(b.Plane.XY*b.Polygon(*pts,align=None),amount=length/2+1,both=True)
    for s in (-1,1):
        part-=cut([(xc+s*(20+v),65+u) for u,v in SLOT])
        for a in (-10,10):
            part-=cut([(xc+a+u,65+s*(10+v)) for u,v in SLOT])
        part-=cyl('z',xc+10*s,65,zc,4.2,length+2)
    return part
def generate():
    P.clear();H.clear();custom.clear()
    # rear face of X truck at Y85. Hole groups on the four X trucks.
    # A01 and A12 stay one-piece plates. A12 keeps the 10 mm thickness and the
    # 100 mm envelope so the upper X trucks, XN, A07 and the sensor keep their seats.
    # Both plates join two 40×20 profiles that carry the Z rails on the 40 mm face.
    rear={-1:block(0,80,180,100,10,100),1:block(0,80,282,100,10,100)}
    ids={-1:'A01',1:'A12'}
    def level(h):return 1 if h>231 else -1
    for x in (-10,10):
        for h in (240,254):
            rear[1]-=hole('A12','y',x,h,75,85,4.5,'X nut M4',(75,79.5,8))
            screw('travelnut','y',x,h,79.5,1,4,16,'back')
    xb=block(0,104,247,30,38,24,1.5,b.Axis.Y)-cyl('x',0,113,247,8.05,32)
    for x in (-10,10):
        for h in (240,254):xb-=hole('XN','y',x,h,85,99,4,'M4 tap')
    put('XN',xb,'gold','xnut',False,True)
    for sx in (-1,1):
        for xc in (22*sx,42*sx):
            for ht in (202,222,272,292):
                rear[level(ht)]-=hole(ids[level(ht)],'y',xc,ht,75,85,3.4,'X M3', (75,78.2,6))
                screw('X','y',xc,ht,78.2,1,3,10,'back')
    for s,k in [(-1,'L'),(1,'R')]:
        xc=32*s
        bar=z2040(xc,126,214)
        # Inner relief keeps 3 mm to N01, A04, A07 and the Ø5 Hall bodies at X = 10.
        bar-=block(s*15,65,237,7,22,164)
        rail=block(xc,51,222,12,8,175)
        # Plate screws tap the 40 mm back face on the rail centre, clear of the ±10 slots.
        for sign,heights in [(-1,(140,160,185)),(1,(255,285,315))]:
            for ht in heights:
                bar-=hole('A02'+k,'y',xc,ht,61,75,4,'M4 tap')
                rear[sign]-=hole(ids[sign],'y',xc,ht,75,85,4.5,'tie M4',(80.5,85,8))
                screw('tie','y',xc,ht,80.5,-1,4,16,'back')
        for ht in range(147,298,25):
            bar-=hole('A02'+k,'y',xc,ht,55,68,3,'M3 tap')
            rail-=cyl('y',xc,51,ht,3.5,10).fuse(cyl('y',xc,49,ht,6,5))
            screw('rail','y',xc,ht,51.5,1,3,12,'rails')
        bar-=hole('A02'+k,'z',xc,65,324,340,5,'M5 tap')
        put('A02'+k,bar,'edge','bars',made=True)
        put('MGN12_'+k,rail,'rail','rails')
    # One-piece slider and split spindle mount
    slide=block(0,36,222,100,12,100)
    for s in (-1,1):
        xc=s*32
        for ht in (196,248):
            truck=block(xc,47,ht,27,10,45.4,1.7,b.Axis.Y)
            truck-=block(xc,50,ht,12.4,6,47)
            for x in (xc-10,xc+10):
                for h in (ht-10,ht+10):
                    truck-=cyl('y',x,43.75,h,3,3.5)
                    slide-=hole('A03','y',x,h,30,42,3.4,'MGN12H M3',(30,33.2,6))
                    screw('truck','y',x,h,33.2,1,3,12,'slide',True)
            put('MGN12H_'+str(xc)+'_'+str(ht),truck,'blue','trucks',True)
    nut=block(0,57,222,30,30,28,2,b.Axis.Y)-z(0,59,207,237,8.05)
    H.append(['N01','z',0,59,208,236,8.05,'Tr8x2 RH','','',''])
    for x in (-10,10):
        for h in (214,230):
            nut-=hole('N01','y',x,h,42,57,4,'M4 tap')
            slide-=hole('A03','y',x,h,30,42,4.5,'nut M4',(30,34.4,8))
            screw('nut','y',x,h,34.4,1,4,20,'slide',True)
    put('N01',nut,'gold','nut',True,True)
    # TR nut runs between two physical overtravel stops at +/-24.
    for h in (179,265):
        name='A04_'+str(h)
        stop=block(0,60,h,30,30,10)-z(0,59,h-6,h+6,12)
        for x in (-11,11):
            stop-=hole(name,'y',x,h,58,75,4,'M4 tap')
            rear[level(h)]-=hole(ids[level(h)],'y',x,h,75,85,4.5,'stop M4',(80.5,85,8))
            screw('stop','y',x,h,80.5,-1,4,20,'back')
        put(name,stop,'green','stops',made=True)
    # Sensors in the gaps beside the screw, outside the X beam height.
    for sign in (-1,1):
        h=222+sign*59
        rear[sign]-=hole(ids[sign],'y',10,h,75,85,5,'M5x0.5 sensor tap')
        put('Hall_'+str(h),cyl('y',10,64,h,4.95,40),'dark','back')
        slide-=hole('A03','y',10,222+sign*37,38.8,42,5.1,'magnet pocket')
        put('Magnet_'+str(h),cyl('y',10,40.5,222+sign*37,5,3),'gold','slide',True)
    saddle=block(0,15.25,215,92,29.5,60,4,b.Axis.Y)-z(0,0,184,246,52)
    outline=[(-46,-.5),(-46,-23),(-35,-30),(35,-30),(46,-23),(46,-.5)]
    cap=b.Pos(0,0,185)*b.extrude(b.Polygon(*outline,align=None),amount=60,dir=(0,0,1))
    cap=cap-z(0,0,184,246,52)
    for s in (-1,1):
        for h in (193,237):
            x=s*33
            saddle-=hole('A05','y',x,h,.5,30,5.5,'mount M5',(.5,8.5,9.5))
            slide-=hole('A03','y',x,h,30,42,5,'M5 tap through')
            screw('mount','y',x,h,8.5,1,5,30,'saddle',True)
        for h in (204,226):
            x=s*36
            saddle-=hole('A05','y',x,h,.5,22,5,'clamp M5 tap')
            cap-=hole('A06','y',x,h,-30,-.5,5.5,'clamp M5',(-30,-20,10))
            screw('cap','y',x,h,-20,1,5,35,'cap',True)
    put('A03',slide,'alu','slide',True,True)
    put('A05',saddle,'edge','saddle',True,True)
    put('A06',cap,'green','cap',True,True)
    # Fixed DB pair above the working thread. Bottom end free.
    support=block(0,60,293,30,30,16)
    support-=hole('A07','z',0,59,285,301,13,'bearing shoulder',(289,301,17))
    lid=block(0,60,303,30,30,4)-hole('A08','z',0,59,301,305,13,'clearance')
    for s in (-1,1):
        x=s*11.5
        for h in (288.5,297.5):
            support-=hole('A07','y',x,h,57,75,4,'M4 tap')
            rear[1]-=hole('A12','y',x,h,75,85,4.5,'bearing M4',(80.5,85,7.8))
            screw('support','y',x,h,80.5,-1,4,20,'back')
        for yy in (49,70):
            x2=s*6.5
            lid-=hole('A08','z',x2,yy,301,305,3.4,'lid M3')
            support-=hole('A07','z',x2,yy,290,301,3,'M3 tap')
            screw('lid','z',x2,yy,305,-1,3,12,'bearing')
    for sign in (-1,1):
        put(ids[sign],rear[sign],'alu','back',made=True)
    put('A07',support,'edge','bearing',made=True)
    put('A08',lid,'alu','bearing',made=True)
    for lo,hi,od,ident,m in [(287,289,9,'spacer1','silver'),(289,295,17,'706a','rail'),(295,301,17,'706b','rail'),(301,305.5,9,'spacer2','silver'),(305.5,310,11,'lock_M6','gold')]:
        put(ident,ring(lo,hi,od,6),m,'bearing')
    shaft=z(0,59,157,287,8).fuse(z(0,59,287,310.5,6),z(0,59,310.5,323,5))
    put('TR8x2',shaft,'silver','screw',made=True)
    put('coupler',ring(312,337,19,5),'green','drive')
    # Motor flange supported by extensions of both rail lands.
    bridge=block(0,59,344,80,50,8)
    bridge-=hole('A09','z',0,59,340,348,23,'pilot')
    for s in (-1,1):
        bridge-=hole('A09','z',s*32,65,340,348,5.5,'tower M5',(342.5,348,10))
        screw('bridge','z',s*32,65,342.5,-1,5,16,'bridge')
    motor=block(0,59,368,42.3,42.3,40,4)
    for x in (-15.5,15.5):
        for y in (43.5,74.5):
            motor-=z(x,y,347,354,3)
            bridge-=hole('A09','z',x,y,340,348,3.5,'motor M3',(340,343.2,6.2))
            screw('motor','z',x,y,343.2,1,3,8,'bridge')
    put('A09',bridge,'alu','bridge',made=True)
    put('NEMA17',motor,'dark','motor')
    put('pilot',z(0,59,346,348,22),'alu','motor')
    put('drive_shaft',z(0,59,326,346,5),'rail','motor')
    put('brake',z(0,59,388,412,40),'black','motor')
    for name,d,a,e,m in [('ER11',19,122,136,'dark'),('neck',26,136,169,'rail'),
                         ('D52',52,169,259,'silver'),('fan',56,259,297,'dark'),
                         ('tool',3.175,106,122,'bit')]:
        put(name,z(0,0,a,e,d),m,'spindle',True)
    return b.Compound(children=[a[0] for a in P.values()],label='R01_Z40')
@model
def axis_z():
    return generate()
def write_step(obj,path):
    stream=io.BytesIO()
    b.export_step(obj,stream)
    path.write_bytes(stream.getvalue())
if __name__=='__main__':
    O.mkdir(exist_ok=True)
    (O/'parts').mkdir(exist_ok=True)
    asm=generate()
    print('Parts',len(P),flush=True)
    mesh=[]
    for name,(ob,mat,grp,moving) in P.items():
        vs,fs=ob.tessellate(.035,.18)
        mesh.append([name,mat,grp,moving,[[round(i,5) for i in v] for v in vs],fs])
    (O/'colors.json').write_text(json.dumps({row[0]:C[row[1]] for row in mesh},indent=2)+'\n')
    (O/'mesh.json').write_text(json.dumps([C,mesh],separators=(',',':')))
    with (O/'holes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';',lineterminator='\n')
        w.writerow(['Part','axis','X','Z if axis Y else Y','from','to','CAD Ø','purpose','cb_start','cb_end','cb_dia'])
        w.writerows(H)
    with (O/'parts.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';',lineterminator='\n')
        w.writerow(['name','group','moving','custom','cm3','X','Y','Z'])
        for name,(ob,mat,grp,moving) in P.items():
            w.writerow([name,grp,int(moving),int(name in custom),round(ob.volume/1000,4),*[round(i,3) for i in ob.bounding_box().size]])
    write_step(asm,O/'R01_Z40.step')
    for name in custom:
        ob=P[name][0]
        ob.parent=None
        write_step(ob,O/'parts'/(name+'.step'))
    print('Exported',len(custom),'individual parts',len(H),'holes')
