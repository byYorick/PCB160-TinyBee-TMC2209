"""Solid 20x20x200 verticals, two flat end plates. Machine coordinates in mm."""
from plates import plates, taps, SHIFTS, BACK_Z, BACK_HEIGHT
import FreeCAD as App, Part
V=App.Vector
def bar(x):
    blank=Part.makeBox(20,20,200,V(x-10,55,140))
    cuts=[Part.makeCylinder(d/2,h,V(*p),V(*axis)) for p,axis,d,h in taps(x)]
    return blank.cut(cuts).removeSplitter()

def relocate(doc):
    """Reuse the two drilling patterns on one rectangular stock, including sensor links."""
    old={o.StepID:o for o in doc.Objects if getattr(o,'StepID','') in ('A01','A12')}
    lower,upper=old['A01'],old['A12']
    stock=lower.Base.Base
    stock.setExpression('Placement.Base.z',None)
    stock.setExpression('Height',None)
    stock.Placement=App.Placement(V(-50,75,BACK_Z),App.Rotation())
    stock.Height=BACK_HEIGHT
    stock.Label='A01 · 100 × 200 × 10'
    for kept,extra,count in ((lower.Base.Tool,upper.Base.Tool,42),(lower.Tool,upper.Tool,40)):
        kept.Links=list(kept.Links)+list(extra.Links)
        assert len(kept.Links)==count
    # Delete only the redundant top stock and aggregate features. Its cylinders
    # are now referenced by the two retained compounds on the same datum.
    obsolete=[upper,upper.Tool,upper.Base,upper.Base.Tool,upper.Base.Base]
    for obj in obsolete:doc.removeObject(obj.Name)
    doc.recompute()
    changed=0
    for o in doc.Objects:
        if getattr(o,'StepID','') not in ('A01','A12'):continue
        for bit in o.OutListRecursive:
            if bit.TypeId!='Part::Cylinder':continue
            p=bit.Placement.Base
            if abs(p.x)==32 and p.z in SHIFTS:
                bit.Placement=App.Placement(V(p.x,p.y,SHIFTS[p.z]),bit.Placement.Rotation)
                changed+=1
    assert changed==4*len(SHIFTS),changed
    doc.recompute()
    assert len(lower.Shape.Solids)==1 and lower.Shape.isValid()
    bb=lower.Shape.optimalBoundingBox(False)
    assert abs(bb.ZMin-BACK_Z)<1e-5 and abs(bb.ZLength-BACK_HEIGHT)<1e-5

def flipped(s,centre,angle):
    s.rotate(V(*centre),V(1,0,0),angle)
    return s

def build(context,add,bolt,box,cyl,ring,cut,metal):
    # Replacements follow the original StepIDs in the native FreeCAD tree.
    for n in ('A01','MGN12_L','MGN12_R'):
        plate=context.pop(n)
        if n.startswith('MGN'):plate.translate(V(0,0,8))
        add(n,plate,'#c9d0d6' if n.startswith('A') else '#bccad2','Z40')
    for n in list(context):
        if not n.startswith(('tie_M4x16_','rail_M3x12_','motor_M3x8_','bridge_M5x16_')):continue
        s=context.pop(n)
        p=s.optimalBoundingBox(False).Center
        x,y,z=[round(v,3) for v in p]
        if n.startswith(('tie','rail')):
            m,l,a,ang=(4,12,80.5,-90) if n.startswith('tie') else (3,10,51.5,90)
            z=SHIFTS.get(z,z) if m==4 else z+8
            fast=flipped(bolt(x,a,z,m,l),(x,a,z),ang)
        elif n.startswith('motor'):
            m,l=3,12
            fast=flipped(bolt(x,y,340,m,l),(x,y,340),180)
        else:
            m,l=5,20 if x<0 else 30
            seat=349 if x<0 else 359
            fast=bolt(x,y,seat,m,l)
            add('Top_Washer_'+str(x),ring(x,y,seat-1,10,1,5.3),metal,'Z40')
        add(n.split('_')[0]+f'_M{m}x{l}_'+n.split('_')[-1],fast,'#53636e','Z40')
    for x,k in [(-32,'L'),(32,'R')]:
        context.pop('A02'+k)
        add('A02'+k,bar(x),'#9baaba','Z40')
        add('Lower_M5x16_'+k,flipped(bolt(x,65,133,5,16),(x,65,133),180),'#53636e','Z40')
        add('Lower_Washer_'+k,ring(x,65,133,10,1,5.3),metal,'Z40')
    context.pop('A09')
    for n,(w,h,t,z,y,holes) in plates.items():
        a=cut(box(-w/2,y,z,w,h,t),*[cyl(u-w/2,y+v,z-1,d,t+2) for u,v,d in holes])
        if n.startswith('X_'):
            a.rotate(V(0,y,z),V(1,0,0),90)
            a.translate(V(0,t,0))
            add(n,a,metal)
        else:add(n,a,'#c9d0d6','Z40')
