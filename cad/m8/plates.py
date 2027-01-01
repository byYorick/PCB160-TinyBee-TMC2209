"""Package one STL mesh in a metric 3MF. Include no device-specific commands or settings."""
from pathlib import Path
import numpy as np
from zipfile import ZipFile,ZIP_DEFLATED
import xml.etree.ElementTree as ET

import os
out=Path(os.environ.get('FRAME_OUT',Path(__file__).resolve().parent/'out'))
for name in ['01_Base','02_Left','03_Right']:
    shift=[10.,10.,0.] if name=='01_Base' else [116.,10.,0.]
    extent=[280,280,46] if name=='01_Base' else [68,280,295]
    a=np.fromfile(out/'STL'/(name+'.stl'),dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')],offset=84)['v'].astype(float)
    vs,idx=np.unique(a.reshape(-1,3),axis=0,return_inverse=True)
    vs+=shift
    types='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
    rels='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
    model=ET.Element('model',{'unit':'millimeter','xml:lang':'ru-RU','xmlns':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'})
    obj=ET.SubElement(ET.SubElement(model,'resources'),'object',id='1',type='model',name=name)
    mesh=ET.SubElement(obj,'mesh')
    v=ET.SubElement(mesh,'vertices')
    for x,y,z in vs:ET.SubElement(v,'vertex',x=f'{x:.7f}',y=f'{y:.7f}',z=f'{z:.7f}')
    faces=ET.SubElement(mesh,'triangles')
    for i,j,k in idx.reshape(-1,3):ET.SubElement(faces,'triangle',v1=str(i),v2=str(j),v3=str(k))
    ET.SubElement(ET.SubElement(model,'build'),'item',objectid='1')
    fn=out/(name+'.3mf')
    with ZipFile(fn,'w',compression=ZIP_DEFLATED) as f:
        f.writestr('[Content_Types].xml',types);f.writestr('_rels/.rels',rels)
        f.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
    with ZipFile(fn) as f:
        assert f.testzip() is None
        root=ET.fromstring(f.read('3D/3dmodel.model'))
        assert len(root.findall('.//{*}object'))==len(root.findall('.//{*}item'))==1
        vertices=np.array([[float(v.get(k)) for k in 'xyz'] for v in root.findall('.//{*}vertex')])
        tris=np.array([[int(t.get(k)) for k in ('v1','v2','v3')] for t in root.findall('.//{*}triangle')])
        assert np.allclose(vertices[tris]-shift,a,atol=1e-6)
        assert np.allclose(vertices.min(0),shift,atol=.001)
        assert np.allclose(vertices.max(0),np.add(shift,extent),atol=.001)
        print(name,'3MF verified: one object, one instance, mm, matches STL. Bounds on bed',vertices.min(0),vertices.max(0))
