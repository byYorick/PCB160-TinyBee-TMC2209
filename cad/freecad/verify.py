"""Reopen the saved file, test nominal geometry, then exercise the sheet in memory."""
import sys, runpy, tempfile
from itertools import combinations
import zipfile
from pathlib import Path
import build as cad
from build import App, Part, params, FILE

def close(a,b,tol=1e-4):
    assert abs(a-b)<tol,(a,b)

def interfaces(data):
    """Check all nominal pairs and the actual bearing plane, separately from tip clearance."""
    shapes={name:o.Shape for name,o in data.items()}
    bounds={n:s.BoundBox for n,s in shapes.items()}
    pairs=0
    for (n,s),(m,q) in combinations(shapes.items(),2):
        a,b=bounds[n],bounds[m]
        if not a.intersect(b):continue
        if any(min(getattr(a,k+'Max'),getattr(b,k+'Max')) -
               max(getattr(a,k+'Min'),getattr(b,k+'Min')) <= 1e-5 for k in 'XYZ'):
            continue
        pairs+=1
        overlap=s.common(q).Volume
        assert overlap<1e-4,(n,m,overlap)
    print('Nominal static assembly:',pairs,'bounding box candidates, no solid overlap above 0.0001 mm3')
    fasteners={r[1]:r for r in cad.rows('Screw_positions.csv')}
    assert len(fasteners)==289
    for name,row in fasteners.items():
        tip=App.Vector(*[float(x.replace(',','.')) for x in row[3:6]])
        length=float(row[6].replace(',','.'))
        bb=bounds[name]
        dims=[bb.XLength,bb.YLength,bb.ZLength]
        k=dims.index(max(dims))
        head=dims[k]-length
        diameter=5 if abs(head-2.75)<.01 else round(head)
        v=App.Vector()
        v[k]=1 if tip[k]>bb.Center[k] else -1
        seat=tip-v*length
        # A flat ring just inside the head footprint must physically touch
        # exactly one seat. The centre is excluded to avoid shank/bore contact.
        radius={3:2.75,4:3.5,5:4.25,6:5}[diameter]
        ring=Part.makeCylinder(radius-.01,.02,seat,v).cut(
             Part.makeCylinder(diameter/2+.1,.02,seat,v))
        supports=[]
        for m,obj in shapes.items():
            if m==name or not ring.BoundBox.intersect(bounds[m]):continue
            if ring.common(obj).Volume>.005:
                # The ring may partly enter a recess. Test its lower face as well.
                under=min(ring.Faces,key=lambda f:(f.CenterOfMass-seat).dot(v))
                if under.common(obj).Area>.25:supports.append(m)
        assert len(supports)==1,(name,'head seat',seat,supports)
    print('289 screw heads: direct bearing contact verified at all nominal seats')

def exported(d):
    import Mesh
    macro=runpy.run_path(str(cad.HERE/'PCB160_Export.FCMacro'))
    with tempfile.TemporaryDirectory() as work:
        dest=macro['export_pcb160'](d,work)
        assert len(Part.read(str(dest/'PCB160.step')).Solids)==514
        for n,dims in [('01_Base',(280,280,46)),('02_Left',(68,280,295)),('03_Right',(68,280,295))]:
            mesh=Mesh.Mesh(str(dest/(n+'.stl')))
            assert mesh.isSolid() and mesh.countComponents()==1,n
            b=mesh.BoundBox
            for actual,nominal in zip((b.XLength,b.YLength,b.ZLength),dims):close(actual,nominal,.02)
        assert len((dest/'Params.csv').read_text(encoding='utf-8-sig').splitlines())==len(params)+1
    print('Macro round trip: STEP 514 solids, 3 connected closed STL meshes, Params.csv OK')

def check(path):
    with zipfile.ZipFile(path) as z:
        assert 'GuiDocument.xml' in z.namelist() and z.testzip() is None
    ref=cad.reference()
    d=App.openDocument(str(path.resolve()))
    d.recompute()
    data={o.StepID:o for o in d.Objects if hasattr(o,'StepID')}
    assert sum(o.TypeId=="App::DocumentObjectGroup" for o in d.Objects)==14
    assert len(data)==514 and set(data)==set(ref)
    def health():
        bad=[(o.Label,o.State) for o in d.Objects if not o.isValid()]
        assert not bad,bad[:10]
        for n,o in data.items():
            assert not o.Shape.isNull() and len(o.Shape.Solids)==1 and o.Shape.isValid(),n
    def bounds(name):return data[name].Shape.BoundBox
    def gap(a,b):
        assert data[a].Shape.common(data[b].Shape).Volume<.001,(a,b)
    health()
    print('FreeCAD', '.'.join(App.Version()[:3]),'| FCStd reopen OK | 514 valid solids | 14 groups')
    interfaces(data)
    exported(d)
    mapped=0
    for name,o in data.items():
        a,b=o.Shape,ref[name]
        close((a.Solids[0].CenterOfMass-b.Solids[0].CenterOfMass).Length,0,.001)
        close(a.Volume,b.Volume,.2 if name=='01_Base' else .002)
        if o.TypeId!='Part::Feature':
            mapped+=1
            for s,t in [(a,b),(b,a)]:
                delta=s.cut(t)
                assert delta.isNull() or abs(delta.Volume)<1e-4,(name,delta.Volume)
    assert mapped==58
    print('514 volumes and centroids OK | 58 native parts, symmetric difference vs STEP < 0.0001 mm3 each direction')
    tab=d.Params
    for i,(name,default,*_) in enumerate(params,2):
        if not isinstance(default,str):close(getattr(tab,name).Value,default)
    close(tab.TipGap.Value,13.4)
    bolts={r[1] for r in cad.rows('Screw_positions.csv')}
    assert len(bolts)==289 and bolts<=set(data)
    print('289 screw names match Screw_positions.csv | tool to FR4 13.4 mm')
    def edit(**changes):
        for i,(name,*_) in enumerate(params,2):
            if name in changes:tab.set('B'+str(i),'='+str(changes[name])+' mm')
        d.recompute()
        for name,val in changes.items():close(getattr(tab,name).Value,val)
        health()
    edit(WorkX=120,WorkY=100,TravelZ=36,PosX=40,PosY=-35,PosZ=-10,ToolOut=14,BoardThick=2)
    close(bounds('Pins').Center.x,-65)
    close(bounds('Pins001').Center.x,65)
    close(bounds('FR4_blank').XLength,140)
    close(bounds('FR4_blank').YLength,120)
    close(bounds('tool').ZMin,98)
    close(bounds('tool').ZMax,112)
    close(bounds('tool').ZMin-bounds('FR4_blank').ZMax,tab.TipGap.Value)
    close(bounds('Hall_163').Center.z,165)
    close(bounds('Hall_281').Center.z,279)
    close(bounds('A03').Center.z,212)
    for n in ('A03','A01','tool','NEMA17','TR8x2','XN'):close(bounds(n).Center.x,40)
    for n in ('Pins','FR4_blank','YD_Nut','POM_spoilboard','Table_215x210'):close(bounds(n).Center.y,-35)
    for pair in [('A01','Hall_163'),('A12','Hall_281'),('FR4_blank','Pins001'),('FR4_blank','Pins'),('YD_Nut','YD_Tr8')]:gap(*pair)
    print('Field 120 x 100 | XYZ +40 -35 -10 | stock, pins, Z sensors, tool extension and gap OK')
    edit(BaseWidth=288,BaseDepth=288,ProfileFace=39.9,ProfileDepth=19.9,
         LeadDia=7.95,RodDia=7.95,SpindleDia=51.9,MotorPitch=30.8,PlateSize=99,
         BridgeWidth=81,BridgeDepth=51,PilotDia=23.2,RailBore=3.45)
    for n in ('01_Base','02_Left','03_Right','Y_Riser_0','Y_Riser_1'):
        close(bounds(n).YMin,-148)
        close(bounds(n).YMax,140)
    close(bounds('01_Base').XLength,288)
    close(bounds('03_Right').XMax,206)
    close(bounds('02_Left').XMin,-206)
    close(bounds('X_2040_212').XLength,396)
    close(bounds('X_2040_212').YLength,19.9)
    close(bounds('X_2040_212').ZLength,39.9)
    close(bounds('Profile_1').XLength,39.9)
    close(bounds('Profile_1').ZLength,19.9)
    close(bounds('Y_Riser_0').ZMax,bounds('Profile_0').ZMin)
    close(bounds('Rail_0').ZMin,bounds('Profile_0').ZMax)
    close(bounds('X_guide_212').YMax,bounds('X_2040_212').YMin)
    close(bounds('X_Tr8').XLength,408)
    close(bounds('Rod_M8_92').XLength,438)
    close(bounds('X_MotorShaft').XMin-bounds('X_Tr8').XMax,3)
    close(bounds('X_MotorBolt_97_5_231_5').Center.y,97.6)
    close(bounds('A03').XLength,99)
    close(bounds('A09').XLength,81)
    close(bounds('A09').YLength,51)
    close(bounds('D52').XLength,51.9)
    for pair in [('01_Base','02_Left'),('01_Base','03_Right'),('01_Base','Rod_M8_92'),
            ('03_Right','X_Coupler'),('X_guide_212','X_2040_212'),('Rail_0','Profile_0'),('A05','D52'),('A06','D52'),
            ('X_NEMA17','X_MotorBolt_97_5_231_5'),('X_Flange','X_MotorBolt_97_5_231_5'),
            ('X_Tr8','XN'),('TR8x2','N01'),('YD_Tr8','YD_Nut')]:gap(*pair)
    print('288 x 288 | beams 396 | X screw 408 | ties 438 | 2040 correction | plates, spindle and NEMA pitch OK')
    edit(**{n:v for n,v,*_ in params if not isinstance(v,str)})
    for n,o in data.items():
        close((o.Shape.Solids[0].CenterOfMass-ref[n].Solids[0].CenterOfMass).Length,0,.001)
        close(o.Shape.Volume,ref[n].Volume,.2 if n=='01_Base' else .002)
    print('Restored all inputs | 514 valid solids, volumes and centroids back at nominal values')
    App.closeDocument(d.Name)

if __name__=='__main__':check(Path(sys.argv[1]) if len(sys.argv)>1 else FILE)
