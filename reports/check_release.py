"""Offline R01 release checks. Run with Python, numpy and ezdxf in a Git checkout."""
from collections import Counter
import csv
from pathlib import Path
import re
import subprocess
import zipfile
import xml.etree.ElementTree as ET

import ezdxf
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'cad/t2c/z40/out'

def rows(path):
    with (OUT / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f, delimiter=';'))[1:]

def screw_lists():
    limits = rows('Screw_limits.csv')
    fasteners = rows('Fasteners.csv')
    positions = rows('Screw_positions.csv')
    buy = rows('Buy_screws.csv')
    assert len(limits) == len(fasteners) == 34
    assert len(positions) == len({r[1] for r in positions}) == 289
    ordered = Counter()
    groups = Counter(r[0] for r in positions)
    for spec,limit in zip(fasteners,limits):
        axis,name,count,iso,size = spec[:5]
        assert spec[:5] == limit[:5] and spec[6:8] == limit[10:12]
        assert groups[axis+' · '+name] == int(count)
        ordered[iso,size] += int(count)
    assert ordered == {(r[0],r[1]):int(r[2]) for r in buy}
    assert len(buy) == len(ordered)
    assert all(float(r[7].lstrip('≥').replace(',','.')) >= .5 for r in positions)
    assert sum(int(r[2]) for r in limits if r[4].split('×')[1]!=r[5]) == 48
    for col,counts in [(-2,(241,0,48)),(-1,(179,8,102))]:
        assert Counter(r[col] for r in positions) == Counter(dict(zip(('Есть запас','Менее 0,5','Упор'),counts)))
    flange = [r for r in rows('2040/Y_Drill.csv') if r[0]=='YD_Flange' and r[4]=='5.5']
    assert len(flange)==4 and all(r[5:]==['+','9.5','6'] for r in flange)
    assert next(r[6] for r in fasteners if r[4]=='M5×65') == 'Ø9,5×6 с тыла'
    print('289 screw positions, 34 groups,',len(ordered),'purchase lines, 48 adjustments and Y flange OK')

def drawings():
    paths = list(OUT.rglob('*.dxf'))
    assert len(paths)==28
    paths.extend((ROOT/'build160/DXF').glob('*.dxf'))
    paths.extend((ROOT/'engraving').glob('*.dxf'))
    assert len(paths)==33
    for path in paths:
        doc=ezdxf.readfile(path)
        assert doc.units==ezdxf.units.MM and len(doc.modelspace()) and not doc.audit().has_errors,path
    def centres(name,layer,x0,y0):
        doc=ezdxf.readfile(ROOT/name)
        return {(e.dxf.center.x-x0,e.dxf.center.y-y0) for e in doc.modelspace()
                if e.dxftype()=='CIRCLE' and e.dxf.layer==layer}
    anchors={(x,y) for x in (-95,95) for y in (-83,83)}
    assert centres('build160/DXF/table.dxf','DRILL_D3_3_TAP_M4',107.5,105)==anchors
    for name in ['build160/DXF/pad.dxf','engraving/pad-engraving.dxf']:
        assert centres(name,'TOP_D8_DEPTH4_5',102.5,100)==anchors
    assert centres('build160/DXF/table.dxf','TOP_D6_5_DEPTH3_3',107.5,105)=={
        (x,y) for x in (-82,-62,62,82) for y in (-38,-18,18,38)}
    print('33 DXF files in mm, matching table, PCB and engraving pad anchors OK')

def solid_z():
    target=ROOT/'cad/chain/out'
    def read(name):
        with (target/name).open(encoding='utf-8-sig',newline='') as f:
            return list(csv.reader(f,delimiter=';'))[1:]
    holes=read('A02.csv')
    assert len(holes)==15
    groups={'front':('M3',2.5,[15,40,65,90,115,140,165]),
            'rear':('M4',3.3,[20,45,96,123,160,175])}
    for side,(tap,diam,expected) in groups.items():
        doc=ezdxf.readfile(target/'DXF'/f'A02_{side}.dxf')
        assert sorted((c.dxf.center.y,c.dxf.center.x,c.dxf.radius*2) for c in doc.modelspace().query('CIRCLE'))==[(h,10,diam) for h in expected]
        assert [int(r[2]) for r in holes if r[3]==tap]==expected
    rear=read('Rear_plates.csv')
    assert len(rear)==42 and all(r[0]=='A01' for r in rear)
    assert not (target/'A12.step').exists() and not (target/'DXF/A12.dxf').exists()
    model=ezdxf.readfile(target/'DXF/A01.dxf').modelspace()
    assert list(model.query('LWPOLYLINE')[0].get_points('xy'))==[(0,0),(100,0),(100,200),(0,200)]
    circles={(c.dxf.center.x,c.dxf.center.y,round(2*c.dxf.radius,3),c.dxf.layer) for c in model.query('CIRCLE')}
    expected=set()
    for r in rear:
        x,h=map(float,r[2:4])
        expected.add((x,h,float(r[5]),'TAP_NOMINAL' if 'tap' in r[4] else 'THROUGH'))
        if r[8]:
            expected.add((x,h,float(r[8]),'BORE_PLUS' if r[7]=='сзади' else 'BORE_MINUS'))
    assert len(circles)==82 and expected==circles
    assert {(float(r[2]),float(r[3])) for r in rear if r[4]=='tie M4'}=={
        (x,h+8) for h in groups['rear'][2] for x in (18,82)}
    items=read('BOM_Z40.csv')
    assert len({r[0] for r in items})==len(items)
    assert next(r[2:4] for r in items if r[0]=='A01')==['1','Al 100×200×10']
    assert all('A12' not in str(r) for r in items)
    assert next(r[2:4] for r in items if r[0]=='A02')==['2','20×20×200']
    assert sum(int(r[2]) for r in read('Screws_XYZ_chain.csv'))==299
    drawings=list((target/'DXF').glob('*.dxf'))
    assert len(drawings)==7
    for path in drawings:
        doc=ezdxf.readfile(path)
        assert doc.units==ezdxf.units.MM and not doc.audit().has_errors
    print('Solid Z40: 15 taps per bar, 7 DXFs, single A01 datums and purchase lists OK')

def print_files():
    parts = ['01_Base','02_Left','Right_X']
    for n in parts:
        source=ROOT/'cad/t2c/open'
        dims=[280,280,46] if n=='01_Base' else [68,280,295]
        path=(OUT/'2040' if n=='Right_X' else source/'STL')/(n+'.stl')
        mesh=np.fromfile(path,dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
        assert np.allclose(np.ptp(mesh.reshape(-1,3),axis=0),dims,atol=.02)
        assert abs(mesh[:,:,2].min()) < .001 and np.linalg.det(mesh).sum()>0
        edges=Counter((tuple(t[i]),tuple(t[(i+1)%3])) for t in mesh for i in range(3))
        assert all(c==1 and edges[b,a]==1 for (a,b),c in edges.items()),n
        if n=='Right_X':continue
        with zipfile.ZipFile(source/(n+'.3mf')) as ar:
            doc=ET.fromstring(ar.read('3D/3dmodel.model'))
            assert doc.get('unit','millimeter')=='millimeter'
            xyz=np.array([[float(v.get(k)) for k in 'xyz'] for v in doc.findall('.//{*}vertex')])
            assert np.allclose(np.ptp(xyz,axis=0),dims,atol=.02)
    print('Frame: all 3 STL closed with oriented edges, 2 matching 3MF extents OK')

def documentation():
    files=set(subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0'))
    md=[ROOT/p for p in files if p.endswith('.md')]
    total=0
    for path in md:
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if '://' in target or target.startswith('#'):continue
            local=(path.parent/target.split('#')[0]).resolve().relative_to(ROOT).as_posix()
            assert local in files or any(f.startswith(local+'/') for f in files),(path,target)
            total+=1
    print(len(md),'Markdown files,',total,'relative paths present in the Git index')

if __name__=='__main__':
    screw_lists()
    drawings()
    solid_z()
    print_files()
    documentation()
