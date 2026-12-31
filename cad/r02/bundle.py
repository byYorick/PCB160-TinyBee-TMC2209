"""Build the local, offline viewer. Input is an unpacked three@0.160.1 npm package."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
out=here/'out'
pkg=Path(sys.argv[1])
license=(pkg/'LICENSE').read_text()
lib=(pkg/'build/three.min.js').read_text()
template=(here/'viewer.html').read_text()
assert '</script>' not in lib
html=template.replace('/* THREEJS */','/*\n'+license+'\n*/\n'+lib+'\n').replace('/* MESHES */',(out/'scene.json').read_text())
(out/'PCB160_3D.html').write_text(html)
