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
    hd={3:5.5,5:8.5,6:10}[d]
    key={3:2.5,5:4,6:5}[d]
    a=cyl('z',0,0,-L/2,d-.06,L).fuse(cyl('z',0,0,d/2,hd,d))
    return a-b.Pos(0,0,d)*b.extrude(b.RegularPolygon(key/sqrt(3),6),amount=d*.55,both=True)
def button():
    # ISO 7380-1 M5 head envelope (crown simplified).
    cap=cyl('z',0,0,1.375,9.5,2.75)
    cap=b.fillet(cap.edges().sort_by(b.Axis.Z)[-1:],1.6)
    return cap.fuse(cyl('z',0,0,-5,4.94,10))-b.Pos(0,0,2.75)*b.extrude(b.RegularPolygon(3/sqrt(3),6),amount=1.6,both=True)
def build():
    P.clear();data.clear()
    # Both rail types sit over a slot on a wide 40 mm face.
    prof=b.Rot(90,0,0)*extrusion(388)
    yprof=b.Rot(0,0,90)*extrusion(300)
    assert tuple(round(i) for i in prof.bounding_box().size)==(388,20,40)
    assert tuple(round(i) for i in yprof.bounding_box().size)==(40,300,20)
    write_step(prof,OUT/'X_388.step');write_step(yprof,OUT/'Y_300.step')
    sl3,sl5=tnut(3),tnut(5)
    b3,b5,b6=screw(3,10),screw(5,20),screw(6,30)
    b75=screw(5,75);low=button()
    for j,x in enumerate([-72,72]):
        s=1 if x>0 else -1
        put(f'Profile_{j}',b.Pos(62*s,0,46)*yprof,'profile','Yfixed')
        strip=rect(62*s,0,26,40,280,20)
        for i in range(12):
            y=-137.5+25*i
            put(f'Y_RailNut_{j}_{i}',b.Pos(x,y,56)*b.Rot(0,0,90)*sl3,'tnut','Yfixed')
            put(f'Y_M3_{j}_{i}',b.Pos(x,y,60.5)*b3,'dark','Yfixed')
        for y in [-122,-39,39,122]:
            strip-=cyl('z',x,y,26,5.6,22)
            put(f'Rail_bolt_{x}_{y}',b.Pos(x,y,-32.5)*b.Rot(180,0,0)*b75,'bolt','Yfixed')
            put(f'Y_Shim_{x}_{y}',cyl('z',x,y,-32,10,1)-cyl('z',x,y,-32,5.4,2),'washer','Yfixed')
            put(f'Y_FootNut_{j}_{y}',b.Pos(x,y,36)*b.Rot(180,0,90)*sl5,'tnut','Yfixed')
        put(f'Y_Riser_{j}',strip,'spacer','Yfixed')
        if s==1:write_step(b.Pos(-62,0,-26)*strip,OUT/'Riser_280.step')
    xs=[-162.5+i*25 for i in range(14)]
    rail=rect(0,94,0,350,8,12)
    rail=rail.cut(*[cyl('y',x,94,0,3.5,10).fuse(cyl('y',x,91.25,0,6,4.5)) for x in xs])
    for h in (202,242):
        put(f'X_2040_{h}',b.Pos(0,108,h+10)*prof)
        put(f'X_guide_{h}',b.Pos(0,0,h)*rail,'rail')
        for i,x in enumerate(xs):
            put(f'X_RailNut_{h}_{i}',b.Pos(x,98,h)*b.Rot(90,0,0)*sl3,'tnut')
            put(f'X_M3_{h}_{i}',b.Pos(x,93.5,h)*b.Rot(90,0,0)*b3,'dark')
    web=rect(0,122,232,388,8,80)
    tools=[]
    for h in (202,222,242,262):
        for x in [-125,-75,-25,25,75,125]:
            tools.append(cyl('y',x,122,h,5.5,10).fuse(cyl('y',x,124.5,h,10.5,5)))
            put(f'X_WebNut_{h}_{x}',b.Pos(x,118,h)*b.Rot(-90,0,0)*sl5,'tnut')
            put(f'X_LowM5_{h}_{x}',b.Pos(x,122,h)*b.Rot(-90,0,0)*low,'dark')
    for s in (-1,1):
        foot=rect(172.5*s,118,187,40,40,10)
        post=rect(172.5*s,132,232,40,12,80)
        for x in [162*s,183*s]:
            foot=foot-through(x,181,193,6.8)-through(x,185.6,193,11.5)
            put('X_bolt_'+str(x),b.Pos(x,118,185.6)*b6,'bolt')
            foot=foot-cyl('z',x,132,187,5.5,12)-cyl('z',x,132,184.25,9.5,6.5)
            post-=cyl('z',x,132,201,5,20)
            put(f'X_FootM5_{x}',b.Pos(x,132,187.5)*b.Rot(180,0,0)*b5,'dark')
        for h in (202,222,242,262):
            for x in ([172.5*s] if h==202 else [162*s,183*s]):
                tools.append(cyl('y',x,122,h,5.5,10))
                post=post-cyl('y',x,132,h,5.5,14)-cyl('y',x,135.5,h,9.5,7)
                put(f'X_EndNut_{h}_{x}',b.Pos(x,118,h)*b.Rot(-90,0,0)*sl5,'tnut')
                put(f'X_EndM5_{h}_{x}',b.Pos(x,132,h)*b.Rot(-90,0,0)*b5,'dark')
        put(f'X_Foot_{s}',foot,'spacer')
        put(f'X_Cheek_{s}',post,'spacer')
        if s==1:
            write_step(b.Pos(-172.5,-118,-182)*foot,OUT/'Foot_40.step')
            write_step(b.Pos(-172.5,-132,-192)*post,OUT/'Cheek_80.step')
    web=web.cut(*tools)
    put('X_Web',web,'web')
    write_step(b.Pos(0,-122,-232)*web,OUT/'Web_388.step')
    print('Portal members',len(P),flush=True)
def omit(n):return n=='Beam' or n in P or n.startswith(('X_washer_','Rail_screws_'))
def mesh_export():
    entries=[r for r in source if not omit(r[0])]
    for n,obj in P.items():
        vs,fs=obj.tessellate(.05,.20)
        entries.append([n,*data[n],[[round(i,5) for i in v] for v in vs],fs])
    (OUT/'scene.json.gz').write_bytes(gzip.compress(json.dumps([pal,entries],separators=(',',':')).encode(),mtime=0))
def generate():
    build();mesh_export()
    old=b.import_step(D.parent/'open'/'PCB160_M8_layout.step')
    keep={o.label:o for o in old.children if not omit(o.label)}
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
        assert keep[n].distance_to(P['X_Foot_'+('1' if n=='03_Right' else '-1')])<1e-5
    for n,q in keep.items():
        if n.startswith('X_block_'):
            for shift in (-90,90):
                bb=bounds(b.Pos(shift,0,0)*q)
                assert bb[0][0]>=-175 and bb[1][0]<=175
                assert all(not overlap(bb,BB[k]) for k in P if k.startswith('X_'))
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
    save(OUT/'Context.step',A.values())
if __name__=='__main__':generate()
