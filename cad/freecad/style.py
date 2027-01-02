"""Write native visibility, camera and colours using FreeCADGui, in a separate process."""
from pathlib import Path
import sys
import FreeCAD as App, Part, Spreadsheet, FreeCADGui as Gui
Gui.showMainWindow()
doc=App.openDocument(str(Path(sys.argv[1]).resolve()))
print('LOADED',len(doc.Objects),flush=True)
doc.recompute()
for o in doc.Objects:
    if o.TypeId=='App::DocumentObjectGroup':
        o.Visibility=True
for o in doc.Objects:
    if not o.isDerivedFrom('Part::Feature'):continue
    view=o.ViewObject
    if not hasattr(o,'StepID'):
        view.Visibility=False
        continue
    tint=o.Tint.lstrip('#')
    view.ShapeColor=tuple(int(tint[i:i+2],16)/255. for i in [0,2,4])
    view.LineColor=(.08,.14,.16)
    view.LineWidth=1.
    view.DisplayMode='Shaded' if o.TypeId=='Part::Feature' or o.StepID.startswith(('Rod_M','Pins')) else 'Flat Lines'
    view.Visibility=True
doc.recompute()
assert sum(o.Visibility for o in doc.Objects if o.isDerivedFrom('Part::Feature'))==514
view=Gui.activeDocument().activeView()
view.setCameraOrientation(App.Rotation(App.Vector(0,0,1),20).multiply(App.Rotation(App.Vector(1,0,0),64)))
view.fitAll()
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
doc.saveAs(str(Path(sys.argv[2]).resolve()))
print('SAVED',flush=True)
# FreeCAD 1.1 SIGSEGVs in View3DInventor teardown if the 3D view is still
# alive at interpreter shutdown, especially with an offscreen Qt platform.
App.closeDocument(doc.Name)
window=Gui.getMainWindow()
if window is not None:
    window.close()
QtWidgets=None
for module in ('PySide6','PySide2','PySide'):
    try:
        QtWidgets=__import__(module+'.QtWidgets',fromlist=['QApplication'])
        break
    except ImportError:
        pass
if QtWidgets is not None:
    app=QtWidgets.QApplication.instance()
    if app is not None:
        app.processEvents()
        app.quit()
        app.processEvents()
