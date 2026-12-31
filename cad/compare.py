"""Сопоставить исходный build160 с заново созданным. Аргумент — корень второй копии."""
import sys, hashlib
from pathlib import Path
import cadquery as cq
import ezdxf

a,b=Path(__file__).resolve().parents[1],Path(sys.argv[1])
assert a.resolve()!=b.resolve()
for name in ['model.py','check.py','engraving/make.py']:
    body=(a/name).read_bytes()
    assert body==(b/name).read_bytes()
    print(name,hashlib.sha256(body).hexdigest())
for name in ['y160','geometry','engraving']:
    logs=[sorted((root/f'reports/{name}.log').read_text().splitlines()) for root in [a,b]]
    assert logs[0]==logs[1]
    print(name,'log OK (line order ignored)')
for folder,pattern,n in [('build160/STL','*.stl',5),('build160/DXF','*.dxf',3),('engraving','*.dxf',2)]:
    paths=[sorted(p.name for p in (root/folder).glob(pattern)) for root in (a,b)]
    assert paths[0]==paths[1] and len(paths[0])==n
    for f in paths[0]:
        p,q=[root/folder/f for root in (a,b)]
        if f.endswith('.stl'):
            assert p.read_bytes()==q.read_bytes()
            print(f,'byte match')
        else:
            def entities(p):
                doc=ezdxf.readfile(p)
                assert doc.units==4 and not doc.audit().has_errors
                for e in doc.modelspace():
                    assert e.dxftype() in ('CIRCLE','LWPOLYLINE')
                    yield (e.dxf.layer,e.dxftype(),(tuple(e.dxf.center),e.dxf.radius) if e.dxftype()=='CIRCLE' else (e.closed,list(e.get_points())))
            assert list(entities(p))==list(entities(q))
            print(f,'DXF geometry match')
for name,count in [('build160/PCB160_Y.step',90),('engraving/pad-engraving.step',1)]:
    def signatures(p):
        for s in cq.importers.importStep(str(p)).solids().vals():
            assert s.isValid()
            bb=s.BoundingBox()
            yield tuple(round(x,6) for x in [bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax,s.Area(),s.Volume(),*s.Center().toTuple()])
    x,y=[sorted(signatures(root/name)) for root in (a,b)]
    assert len(x)==count and x==y
    print(name,count,'valid solids per file. BBox, surface, volume, centroid match to 6 decimals')
