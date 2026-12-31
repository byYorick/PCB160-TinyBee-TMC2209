"""Assemble named subassemblies from machine.py. Validate saved geometry."""
from pathlib import Path
import json
import cadquery as cq
out=Path(__file__).resolve().parent/'out'
palette,scene=json.loads((out/'scene.json').read_text())
models={n:(cq.Shape.importBrep(str(out/(n+'.brep'))),c,g) for n,c,g,*_ in scene}
for enclosure,name in [(False,'PCB160_R02'),(True,'PCB160_R02_guard')]:
    a=cq.Assembly(name=name)
    groups={}
    count=0
    for n,(s,c,g) in models.items():
        if not enclosure and g in ('shell','door'):continue
        col=palette[c]
        rgb=[int(col[k:k+2],16)/255 for k in (0,2,4)]
        if g not in groups:groups[g]=cq.Assembly(name='unit_'+g)
        groups[g].add(s,name=n,color=cq.Color(*rgb,.19 if c=='glass' else 1.))
        count+=len(s.Solids())
    for g,sub in groups.items():a.add(sub)
    file=out/(name+'.step')
    a.export(str(file))
    part=cq.importers.importStep(str(file)).val()
    sol=part.Solids()
    assert count==len(sol) and all(s.isValid() for s in sol)
    b=part.BoundingBox()
    print(name,len(sol),'valid solids. Box in mm:',[round(z,2) for z in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)],flush=True)
