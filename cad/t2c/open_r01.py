"""PCB160 R01 M8. Reuse the V1 shoe and beam interface. Dimensions in mm."""
import io
from pathlib import Path
import build123d as bd
from cad import model
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "m8" / "out"
OUT = HERE / "open"
def volume(shape):
    return sum(s.volume for s in shape.solids()) if shape is not None else 0.
def box(x0,x1,y0,y1,z0,z1):
    return bd.Pos(x0,y0,z0)*bd.Box(x1-x0,y1-y0,z1-z0,align=(bd.Align.MIN,)*3)
def yz(a,b,pts,r=0):
    poly=bd.Polygon(*pts,align=None)
    if r: poly=bd.fillet(poly.vertices(),r)
    return bd.Pos(a,0,0)*bd.extrude(bd.Plane.YZ*poly,amount=b-a,dir=(1,0,0))
def source(name,dx):
    return bd.Pos(dx,-140,-30)*bd.import_step(OLD/(name+'.step')).solids()[0]
def right_post():
    v1=source('03_Right',134)
    foot=v1 & box(130,210,-150,150,-31,16)
    cap=v1 & box(130,210,-150,150,182,270)
    # The outer chord runs from the front shoe to the beam with no through slots.
    body=yz(140,202,[(-101,15),(140,15),(140,182),(77,182),(63,168)])
    # Give the X carriage 3 mm at X = 90, preserving the wider foot.
    inset=bd.Plane.XZ*bd.Polygon((135,14),(140,14),(140,74),(148,110),(148,190),(135,190),align=None)
    body=body-bd.extrude(inset,amount=155,both=True)
    windows=[
        [(-58,26),(-18,66),(-18,26)],
        [(0,26),(0,84),(58,26)],
        [(14,98),(77,158),(77,35)]]
    for tri in windows:
        body=body-yz(138,205,tri,5)
    # Shallow flutes with floors parallel to the slope. Vertical depth 11 mm.
    rise=153/164
    def floor(y):return 15+(y+101)*rise-11
    ramp=yz(138,205,[(-95,floor(-95)),(65,floor(65)),(65,185),(-95,185)])
    for lo,hi in [(-79,-18),(-2,54)]:
        slot=bd.Pos(175,(lo+hi)/2,0)*bd.RectangleRounded(28,hi-lo,6)
        body=body-(bd.extrude(slot,amount=190)&ramp)
    # Nut slots and bolt holes below the original beam saddle.
    for x in [162,183]:
        body=body-box(x-5.3,x+5.3,112.9,145.1,158.7,164)
        body=body-bd.Pos(x,118,152)*bd.Cylinder(3.4,32,align=(bd.Align.CENTER,bd.Align.CENTER,bd.Align.MIN))
    right=foot.fuse(body,cap).clean()
    assert len(right.solids())==1 and right.is_valid
    right=right.solids()[0]
    for y,z in [(-33,36),(16,44),(58,98)]:
        assert volume(right & box(135,204,y-2,y+2,z-2,z+2))<1e-5
    for y in range(-78,55):
        for x in [154,175,195]:
            assert right.is_inside((x,y,floor(y)-2)),(x,y)
    return right
@model
def open_r01():
    base=source('01_Base',-140)
    right=right_post()
    left=bd.mirror(right,about=bd.Plane.YZ)
    for part,label in [(base,'Base'),(left,'Left'),(right,'Right')]:
        assert part.is_valid and len(part.solids())==1
        part.label=label
        part.color='#097670'
        print(label,part.bounding_box(),round(part.volume/1000,3),'cm3')
    for post in (right,left):
        assert volume(base & post)<.001
        for y in (-62,92):
            gauge=bd.Pos(0,y,-10)*bd.Rot(0,90,0)*bd.Cylinder(4.78,430)
            assert volume(post & gauge)<.001 and volume(base & gauge)<.001
    return bd.Compound(children=[base,left,right],label='R01 open')
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    asm=open_r01.function()
    part=asm.children[2]
    part.parent=None
    buf=io.BytesIO()
    bd.export_step(part,buf)
    (OUT/'post_assembly.step').write_bytes(buf.getvalue())
