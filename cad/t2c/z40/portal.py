"""PCB160. Retrofit the R01 beam seat and align X/Y to four pieces of slot-6 2040.
Cross-section and T-nuts are clearance models, not manufacturing drawings of an extrusion.
"""
from axis import b,O,D,write_step,block,cyl
import gzip,json
from copy import copy,deepcopy
from math import sqrt
OUT=O/'2040'
OUT.mkdir(exist_ok=True)
P={}; data={}
pal,source=json.loads(gzip.decompress((D/'open_scene.json.gz').read_bytes()))
pal.update(profile='#849baa', spacer='#2c827e',web='#738b9b', tnut='#a99a78')
def put(name,obj,mat='profile',g='Xfixed'):
    name=name.replace(".", "_")
    assert obj.is_valid and len(obj.solids())==1,name
    c=deepcopy(obj.solids()[0]);c.label=name;c.color=pal[mat]
    P[name]=c; data[name]=(mat,g)
def rect(x,y,z,a,d,h):return block(x,y,z,a,d,h)
def through(x,lo,hi,diam):return cyl('z',x,118,(lo+hi)/2,diam,hi-lo)
def extrusion(L):
    # local Y is the long side (40); Z is the short side (20)
    part=rect(0,0,0,L,40,20)
    slot=[(-3,1),(3,1),(3,-2.2),(5,-2.2),(5,-4),(2,-7.8),(-2,-7.8),(-5,-4),(-5,-2.2),(-3,-2.2)]
    def cut(pts):
        return b.extrude(b.Plane.YZ*b.Polygon(*pts,align=None),amount=L/2+1,both=True)
    for s in (-1,1):
        part-=cut([(s*(20+v),u) for u,v in slot])
        for a in [-10,10]:
            part-=cut([(a+u,s*(10+v)) for u,v in slot])
        part-=cyl('x',0,10*s,0,4.2,L+2)
    return part
def tnut(d):
    # normal points down -Z from the mouth into the slot. Sloped edges allow tool clearance.
    poly=[(-4.8,-2.2),(4.8,-2.2),(4.8,-3.9),(3.1,-6.2),(-3.1,-6.2),(-4.8,-3.9)]
    return b.extrude(b.Plane.YZ*b.Polygon(*poly,align=None),amount=5,both=True)-cyl('z',0,0,-4,d+.04,7)
def screw(d,L):
    hd={3:5.5,4:7,5:8.5,6:10}[d]
    key={3:2.5,4:3,5:4,6:5}[d]
    a=cyl('z',0,0,-L/2,d-.06,L).fuse(cyl('z',0,0,d/2,hd,d))
    return a-b.Pos(0,0,d)*b.extrude(b.RegularPolygon(key/sqrt(3),6),amount=d*.55,both=True)
def button(L=10):
    # ISO 7380-1 M5 head envelope (crown simplified).
    cap=cyl('z',0,0,1.375,9.5,2.75)
    cap=b.fillet(cap.edges().sort_by(b.Axis.Z)[-1:],1.6)
    return cap.fuse(cyl('z',0,0,-L/2,4.94,L))-b.Pos(0,0,2.75)*b.extrude(b.RegularPolygon(3/sqrt(3),6),amount=1.6,both=True)
def piece(name,shape,mat='spacer',g='Xfixed'):
    put(name,shape,mat,g)
    write_step(shape,OUT/(name+'.step'))
def drill(o,ax,x,y,h,d,t):return o-cyl(ax,x,y,h,d,t)
def fast(n,x,y,h,d,L,direction,g='Xfixed'):
    # head bearing plane at x,y,h. Direction points from head to tip.
    rot={'-x':(0,90,0),'+x':(0,-90,0),'+y':(90,0,0),'-y':(-90,0,0)}
    put(n,b.Pos(x,y,h)*b.Rot(*rot[direction])*screw(d,L),'dark',g)
def shaft(a,e,d):return cyl('x',(a+e)/2,113,247,d,e-a)
def sleeve(n,a,e,d,inner,m='steel'):
    put('X_'+n,shaft(a,e,d)-shaft(a-1,e+1,inner),m)
def drive(cheeks):
    # Fixed DB pair to the right, floating inner ring on the left journal.
    v=shaft(-161,162,8).fuse(shaft(-178,-161,6),shaft(162,185,6),shaft(185,222,5))
    piece('X_Tr8',v,'rail')
    for s in (-1,1):
        right=s==1
        face=176 if right else -170
        inner=154*s
        width=abs(face-inner)
        bearing=rect((face+inner)/2,113,247,width,26,26)
        bearing-=shaft(min(face,inner)-1,max(face,inner)+1,13)
        bearing-=shaft(164,177,17) if right else shaft(-171,-164,17)
        cover=rect(face+s*2,113,247,4,26,26)-shaft(face-5,face+5,12)
        for y in (104,122):
            for h in (240.5,253.5):
                cover-=cyl('x',face+2*s,y,h,3.4,6)
                bearing-=cyl('x',face-5*s,y,h,3,11)
                fast(f'X_CoverBolt_{s}_{y}_{h}',face+4*s,y,h,3,12,'-x' if right else '+x')
        for x in ([159,171] if right else [-158,-166]):
            for h in (237,257):
                bearing-=cyl('y',x,122,h,3,10)
                cheeks[s]=cheeks[s]-cyl('y',x,132,h,3.4,14)-cyl('y',x,137,h,6.2,4.4)
                fast(f'X_HousingBolt_{x}_{h}',x,134.8,h,3,14,'-y')
        piece('X_Housing_'+str(s),bearing,'web')
        piece('X_Lid_'+str(s),cover,'alu')
    for a,e,d,n in [(162,164,9,'Collar'),(164,170,17,'706A'),(170,176,17,'706B'),(176,180.5,9,'Spacer'),(180.5,185,11,'LockM6'),(-170,-164,17,'606ZZ')]:
        sleeve(n,a,e,d,6)
    sleeve('Coupler',211,236,19,5,'teal')
    # Rear extension with removable perpendicular NEMA17 flange.
    ext=rect(202.5,146,247,100,8,100)
    pad=rect(172.5,140,247,40,4,80)
    for x in (162,183):
        for h in (222,272):
            ext=ext-cyl('y',x,146,h,5.5,10)-cyl('y',x,148.2,h,10.5,5.6)
            pad-=cyl('y',x,140,h,5.5,6)
            put(f'X_ExtBolt_{x}_{h}',b.Pos(x,145.4,h)*b.Rot(-90,0,0)*button(25),'dark')
    flange=rect(246,112,247,8,60,60)-shaft(241,251,23)
    for h in (222,247,272):
        ext=ext-cyl('y',246,146,h,4.5,10)-cyl('y',246,148.25,h,8,5.5)
        flange-=cyl('y',246,135,h,4,16)
        fast('X_ElbowBolt_'+str(h),246,145.5,h,4,16,'-y')
    motor=block(274,113,247,48,42.3,42.3,3,b.Axis.X)
    for y in (97.5,128.5):
        for h in (231.5,262.5):
            motor-=cyl('x',252.5,y,h,3,6)
            flange=flange-cyl('x',246,y,h,3.5,10)-cyl('x',243.1,y,h,6.2,4.2)
            fast(f'X_MotorBolt_{y}_{h}',245.2,y,h,3,8,'+x')
    for n,obj,m in [('X_Extension',ext,'web'),('X_Shim',pad,'alu'),('X_Flange',flange,'spacer')]:
        piece(n,obj,m)
    put('X_NEMA17',motor,'black');put('X_Pilot',shaft(248,250,22),'metal')
    put('X_MotorShaft',shaft(225,248,5),'steel')
Y_OLD={'M3_carriages','M4_pad','MGN12H','02_Motor_mount','NEMA17','Motor_screws','T8x2','03_Guard','04_Nut_bracket','Brass_nut','Nut_screws','M4_holder'}
def ydrive():
    # Coordinates in assembly mm. Y increases towards the motor.
    def shaft(lo,hi,d):return cyl('y',0,(lo+hi)/2,43,d,hi-lo)
    def fixed(n,obj,mat='steel'):put('YD_'+n,obj,mat,'Yfixed')
    def part(n,obj,mat='web',g='Yfixed'):piece('YD_'+n,obj,mat,g)
    spindle=shaft(-137,-125,6).fuse(shaft(-125,119,8),shaft(119,142,6),shaft(142,163,5))
    part('Tr8',spindle,'rail')
    for n,a,e,d in [('606ZZ',-136,-130,17),('Inner',119,121,9),('706A',121,127,17),
                    ('706B',127,133,17),('Outer',133,137.5,9),('LockM6',137.5,142,11)]:
        fixed(n,shaft(a,e,d)-shaft(a-1,e+1,6))
    fixed('Coupler',shaft(152,177,19)-shaft(151,178,5),'teal')
    # One bronze nut, directly bolted to the existing table.
    nut=rect(0,0,51,46,20,36)-shaft(-11,11,8.05)
    for x in (-18,18):
        nut-=cyl('z',x,0,61.5,4,17)
        put(f'YD_NutBolt_{x}',b.Pos(x,0,76.5)*screw(4,20),'dark','Y')
    part('Nut',nut,'brass','Y')
    # Keep the original through holes, lower washers and nuts of R01.
    for side in ('Front','Rear'):
        rear=side=='Rear'
        w,t,face,sign,anchor,spacing=(80,25,133,1,115,26) if rear else (50,20,-136,-1,-128,18)
        blockY=rect(0,face-sign*t/2,38.5,w,t,45)-shaft(-140,140,13)
        blockY-=shaft(121,134,17) if rear else shaft(-137,-130,17)
        lid_t=4 if rear else 6
        lid=rect(0,face+sign*lid_t/2,43,26,lid_t,26)
        lid-=shaft(132,138,12) if rear else shaft(-140,-135,12)
        for x in [-spacing,spacing]:
            blockY=blockY-cyl('z',x,anchor,39,5.5,48)-cyl('z',x,anchor,57.5,9.5,9)
            fixed(f'Anchor_{side}_{x}',b.Pos(x,anchor,53)*screw(5,90),'dark')
        for x in (-9,9):
            for z in (36.5,49.5):
                lid-=cyl('y',x,face+sign*lid_t/2,z,3.4,lid_t+2)
                blockY-=cyl('y',x,face-sign*5,z,3,12)
                fast(f'YD_CapBolt_{side}_{x}_{z}',x,face+lid_t*sign,z,3,12,'-y' if rear else '+y','Yfixed')
        if rear:
            for x in (-34,34):
                for z in (30,50):blockY-=cyl('y',x,125,z,5,18)
        part(side,blockY)
        part(side+'Cap',lid,'alu')
    flange=rect(0,187,41,80,8,50)-shaft(182,192,23)
    motor=block(0,215,43,42.3,48,42.3,3,b.Axis.Y)
    for x in (-34,34):
        link=rect(x,158,40,12,50,30)
        for z in (30,50):
            link-=cyl('y',x,158,z,5.5,52)
            flange=flange-cyl('y',x,187,z,5.5,10)-cyl('y',x,188.5,z,9.5,7)
            fast(f'YD_LinkBolt_{x}_{z}',x,185,z,5,65,'-y','Yfixed')
        part('Link_'+str(x),link,'alu')
    for x in (-15.5,15.5):
        for z in (27.5,58.5):
            motor-=cyl('y',x,193.5,z,3,6)
            flange=flange-cyl('y',x,187,z,3.5,10)-cyl('y',x,184.1,z,6.2,4.2)
            fast(f'YD_MotorBolt_{x}_{z}',x,186.2,z,3,8,'+y','Yfixed')
    part('Flange',flange,'spacer')
    fixed('Motor',motor,'black')
    fixed('Pilot',shaft(189,191,22),'metal')
    fixed('Shaft',shaft(166,189,5))

def build():
    P.clear();data.clear()
    prof=b.Rot(90,0,0)*extrusion(388)
    yprof=b.Rot(0,0,90)*extrusion(300)
    write_step(prof,OUT/'X_388.step');write_step(yprof,OUT/'Y_300.step')
    sl3,sl5=tnut(3),tnut(5)
    b3,b5,b6=screw(3,10),screw(5,20),screw(6,30)
    b55=screw(5,55);low=button();low18=button(18)
    # Rails sit on the 40 mm face of the Y 2040. The former 8 mm Y_Top strips
    # are gone, so the profiles move 8 mm toward the rails and the risers grow
    # by 8 mm to keep the PETG seat. The 2040 slots are at ±10 mm from the rail
    # centre, so the rail screws tap into the profile face. Rail, truck and
    # table heights stay put.
    ys=[-137.5+25*i for i in range(12)]
    for j,x in enumerate([-72,72]):
        beam=b.Pos(x,0,46)*yprof
        for y in ys:
            beam-=cyl('z',x,y,52,3,8)
        put(f'Profile_{j}',beam,'profile','Yfixed')
        strip=rect(x,0,26,40,280,20)
        for i,y in enumerate(ys):
            put(f'Y_M3_{j}_{i}',b.Pos(x,y,60.5)*b3,'dark','Yfixed')
        for u in [x-10,x+10]:
            for y in range(-100,101,50):
                strip=strip-cyl('z',u,y,26,5.5,22)-cyl('z',u,y,18.3,9.5,6.6)
                put(f'Y_FootNut_{u}_{y}',b.Pos(u,y,36)*b.Rot(180,0,90)*sl5,'tnut','Yfixed')
                put(f'Y_PadBolt_{u}_{y}',b.Pos(u,y,21.6)*b.Rot(180,0,0)*screw(5,20),'dark','Yfixed')
        for y in [-122,-39,39,122]:
            strip-=cyl('z',x,y,26,5,22)
            put(f'Rail_bolt_{x}_{y}',b.Pos(x,y,-31.5)*b.Rot(180,0,0)*b55,'bolt','Yfixed')
        piece(f'Y_Riser_{j}',strip,'spacer','Yfixed')
    xs=[-162.5+i*25 for i in range(14)]
    rail=rect(0,94,0,350,8,12)
    rail=rail.cut(*[cyl('y',x,94,0,3.5,10).fuse(cyl('y',x,91.25,0,6,4.5)) for x in xs])
    # Rails sit on the 40 mm face of the X 2040. The former 8 mm strips are gone,
    # so the profiles move 8 mm toward the rails. The 2040 slots are at ±10 mm
    # from the rail centre, so the rail screws tap into the profile face.
    # The rear web and cheeks stay put to keep the X nut and screw drive clear.
    for h in (212,282):
        beam=b.Pos(0,108,h)*prof
        for x in xs:
            beam-=cyl('y',x,102,h,3,8)
        put(f'X_2040_{h}',beam)
        put(f'X_guide_{h}',b.Pos(0,0,h)*rail,'rail')
        for i,x in enumerate(xs):
            put(f'X_M3_{h}_{i}',b.Pos(x,93.5,h)*b.Rot(90,0,0)*b3,'dark')
    web=rect(0,130,247,280,8,110)
    tools=[]
    for h in (202,222,272,292):
        for x in [-125,-75,-25,25,75,125]:
            tools.append(cyl('y',x,130,h,5.5,10).fuse(cyl('y',x,132.7,h,10.5,4.6)))
            put(f'X_WebNut_{h}_{x}',b.Pos(x,118,h)*b.Rot(-90,0,0)*sl5,'tnut')
            put(f'X_LowM5_{h}_{x}',b.Pos(x,130.4,h)*b.Rot(-90,0,0)*low18,'dark')
    piece('X_Web',web.cut(*tools),'web')
    cheeks={}
    for s in (-1,1):
        foot=rect(172.5*s,118,187,40,40,10)
        post=rect(172.5*s,132,247,40,12,110)
        for x in [162*s,183*s]:
            foot=foot-through(x,181,193,6.8)-through(x,185.6,193,11.5)
            put('X_bolt_'+str(x),b.Pos(x,118,185.6)*b6,'bolt')
            foot=foot-cyl('z',x,132,187,5.5,12)-cyl('z',x,132,184.25,9.5,6.5)
            post-=cyl('z',x,132,201,5,20)
            put(f'X_FootM5_{x}',b.Pos(x,132,187.5)*b.Rot(180,0,0)*b5,'dark')
        for h in (202,222,272,292):
            for x in ([172.5*s] if h==202 else [162*s,183*s]):
                post-=cyl('y',x,132,h,5.5,14)
                put(f'X_EndNut_{h}_{x}',b.Pos(x,118,h)*b.Rot(-90,0,0)*sl5,'tnut')
                if s==1 and h in (222,272):continue
                post-=cyl('y',x,135.7,h,9.5,6.6)
                fast(f'X_EndM5_{h}_{x}',x,132.4,h,5,20,'-y')
        piece(f'X_Foot_{s}',foot)
        cheeks[s]=post
    drive(cheeks)
    ydrive()
    for s,post in cheeks.items():piece(f'X_Cheek_{s}',post)
    print('Portal members',len(P),flush=True)
def omit(n):return n in Y_OLD or n.startswith('Drive_bolt_') or n=='Beam' or n in P or n.startswith(('X_block_','X_guide_')) or n.startswith(('X_washer_','Rail_screws_'))
def mesh_export():
    entries=[r for r in source if not omit(r[0])]
    for n,obj in P.items():
        vs,fs=obj.tessellate(.05,.20)
        entries.append([n,*data[n],[[round(i,5) for i in v] for v in vs],fs])
    (OUT/'scene.json.gz').write_bytes(gzip.compress(json.dumps([pal,entries],separators=(',',':')).encode(),mtime=0))
def seat_z(blank,x,y,bore,counterbore,seat):
    return blank-cyl('z',x,y,seat,bore,30)-cyl('z',x,y,seat+5,counterbore,10)

def generate():
    build()
    old=b.import_step(D.parent/'open'/'PCB160_M8_layout.step')
    for o in old.children:
        if o.label=='03_Right':
            obj=o.solids()[0]-shaft(193,204,14)
            put('03_Right',obj,'petg','body')
            local=b.Pos(-134,140,30)*obj
            write_step(local,OUT/'Right_X.step')
            b.export_stl(local,OUT/'Right_X.stl',tolerance=.025,angular_tolerance=.12)
        if o.label.startswith('X_block_'):
            x,h=map(int,o.label.split('_')[-2:])
            h2={202:212,242:282}[h]
            put(f'X_block_{x}_{h2}',b.Pos(0,0,h2-h)*o.solids()[0],'bright','XZ')
        # Legacy CAD used a through-hole helper with 0.1 mm overrun on both
        # ends of blind counterbores. Keep the extra cut on the open side only.
        if o.label in ('Rail_0','Rail_1'):
            x=(-72,72)[int(o.label[-1])]
            rail=rect(x,0,60,12,300,8)
            for i in range(12):
                y=-137.5+25*i
                rail=seat_z(rail,x,y,3.5,6,60.5)
            put(o.label,rail,'rail','Yfixed')
        if o.label=='POM_spoilboard':
            pad=block(0,0,86,205,200,10,3)
            for x in (-95,95):
                for y in (-83,83):
                    pad=seat_z(pad,x,y,4.5,8,86.5)
            for x in (-85,85):
                pad-=cyl('z',x,0,86.7,3,9)
            put(o.label,pad,'ivory','Y')
        if o.label=='Table_215x210':
            table=block(0,0,75,215,210,12,4)
            for x in (-82,-62,62,82):
                for y in (-38,-18,18,38):
                    table=seat_z(table,x,y,3.5,6.5,77.7)
            for x in (-18,18):
                table=seat_z(table,x,0,4.5,8,76.5)
            for x in (-95,95):
                for y in (-83,83):
                    table-=cyl('z',x,y,75,4,14)
                    put(f'M4_pad_{x}_{y}',b.Pos(x,y,86.5)*screw(4,12),'dark','Y')
            put(o.label,table,'steel','Y')
        if o.label=='MGN12H':
            for truck in o.solids():
                x,y,_=map(round,truck.bounding_box().center())
                for xc in (x-10,x+10):
                    for yc in (y-10,y+10):
                        # Refill the last 0.5 of the previous 4 mm pilot.
                        truck=truck.fuse(cyl('z',xc,yc,65.2,3.1,.6))
                        put(f'M3_carriages_{xc}_{yc}',b.Pos(xc,yc,77.7)*screw(3,11.7),'dark','Y')
                put(f'Ytruck_{x}_{y}',truck,'blue','Y')
    mesh_export()
    keep={o.label:o for o in old.children if not omit(o.label) and not o.label.startswith('X_block_')}
    # Exact interference against all retained structure, including rail screws and square nuts.
    def bounds(o):
        bb=o.bounding_box()
        return list(bb.min),list(bb.max)
    def overlap(a,c):
        return all(min(a[1][k],c[1][k])>max(a[0][k],c[0][k])+1e-5 for k in range(3))
    A={**keep,**P};BB={n:bounds(o) for n,o in A.items()}
    failed=[];count=0
    for n,o in P.items():
        for k,r in A.items():
            if k in P and n>=k:continue
            if not overlap(BB[n],BB[k]):continue
            q=o&r; count+=1
            v=0 if q is None else sum(s.volume for s in q.solids())
            if v>1e-4:
                print('Conflict',n,k,round(v,5),flush=True);failed.append((n,k))
    print('Exact overlap checks',count,'failures',len(failed),flush=True)
    assert not failed
    for n in ('03_Right','02_Left'):
        assert A[n].distance_to(P['X_Foot_'+('1' if n=='03_Right' else '-1')])<1e-5
    for n,q in A.items():
        if n.startswith('X_block_'):
            for shift in (-90,90):
                bb=bounds(b.Pos(shift,0,0)*q)
                assert bb[0][0]>=-175 and bb[1][0]<=175
                assert all(not overlap(bb,BB[k]) for k in P if k.startswith('X_') and not k.startswith('X_block_'))
    for o in A.values():o.parent=None
    def save(path,objs):
        a=b.Compound(children=[copy(x) for x in objs],label=path.stem)
        write_step(a,path)
        chk=b.import_step(path)
        assert chk.is_valid and len(chk.solids())==len(a.solids())
        assert len(set(q.label for q in chk.children))==len(a.children),path
        print(path.name,len(chk.solids()),'solids, readback OK',flush=True)
    save(OUT/'Portal_2040.step',[o for n,o in A.items() if n.startswith('X_') and not n.startswith('X_block')])
    save(OUT/'Four_profiles.step',[o for n,o in P.items() if n.startswith(('X_2040','Profile_'))])
    save(OUT/'Y_Drive.step',[o for n,o in A.items() if n.startswith(('YD_','Drive_washer_','Drive_nut_'))])
    save(OUT/'Context.step',A.values())
if __name__=='__main__':generate()
