"""E-stop location for the optional CYD assembly only. Dimensions in mm."""
import FreeCAD as App
import Part
X,Y,Z=-245.,-26.,148.
V=App.Vector
# The frame base remains a native Part::Cut driven by Params.
def omit_old_bores(d):
    base=next(o for o in d.Objects if getattr(o,'StepID',None)=='01_Base')
    pocket=base.Base
    opening=pocket.Base
    assert (pocket.Label,opening.Label)==('Выборка кнопки','Аварийная кнопка')
    base.Base=opening.Base
    remove=[pocket.Name,opening.Name,pocket.Tool.Name,opening.Tool.Name]
    for name in remove:d.removeObject(name)
    d.recompute()
    assert base.Shape.isValid() and len(base.Shape.Solids)==1
    return base.Shape.copy()

def cylinder(z,r,h):
    return Part.makeCylinder(r,h,V(X,Y,z))

def make_stop(button,stem):
    def ann(z,r,h,hole):return cylinder(z,r,h).cut(cylinder(z-1,hole,h+2))
    def shift(s):
        a=s.copy()
        a.translate(V(X-117,Y+100,149-20))
        return a
    # Contact block, fasteners and colours represent purchasing envelopes.
    return {
        'Button':(shift(button),'#e12a16'),
        'Stem':(shift(stem),'#161c23'),
        'Ring':(ann(148,23,1,11.25),'#ffbd13'),
        'ES_Collar':(ann(149,15,5,9.5),'#161c23'),
        'ES_Barrel':(cylinder(137.3,11,11.7),'#3a4855'),
        'ES_Backing':(ann(143.3,18,1.5,11.25),'#a2acb6'),
        'ES_Nut':(ann(137.3,15,6,11.1),'#29313a'),
        'ES_Block':(Part.makeBox(26,24,30.3,V(X-13,Y-12,107)),'#465767'),
    }
