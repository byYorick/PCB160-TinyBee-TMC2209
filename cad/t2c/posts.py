"""PCB160 R01 M8 -> t2c: side posts (right / left) as thin-wall boxes with the X-beam seat.

Source of every interface: cad/m8/frame.py (lines 128-166 build ``right``; ``key()``
fixes the pin outline). Design brief: cad/t2c/frame-redesign.md.

Units mm. Assembly datum is kept: +Z up, +Y towards the motor. The right post
lives at X 134..202 (X=140 is its front/load-bearing face, X=202 its outer face);
the left post is its exact mirror about the YZ plane. Only the print colour and
labels are added here; the second post is not re-modelled by hand.

Architecture (right post):
  * box X 140..202, Y -140..140, Z -30..265, 0 % infill; the only interruption
    of the shell is the agreed X-beam opening in the front wall X=140..141.6,
    Y 97.6..138.4, Z 182..262 (the bolted Al beam closes that section);
  * tower Z 16..265: walls X=140/202 and Y=+-140 are 1.6 mm solid (apart from
    the beam opening), the top plate Z 262..265 is 3 mm over the whole
    62 x 280 footprint and is locally thickened downward: a 5 mm wide
    perimeter rim gives 5 mm total, a 6 mm wide strip over each diaphragm
    gives 4 mm total (so local thickness 4...5 mm);
  * three internal XZ diaphragms, 1.6 mm, at Y=-62, +92 (M8 tie axes) and
    Y=+118 (under the X beam axis, running up to the seat shelf at Z=182);
  * X-beam seat copied from frame.py lines 143-151 / 215-221: the beam
    (X -194..194, Y 98..138, Z 182..262, 3 mm wall) rests on a 1.6 mm sole
    shelf whose top is the old back plane Z=182; its front face is located by
    a 2.4 mm lip whose seat face is the old lip plane Y=97.6; its end (X=194)
    faces a 2.4 mm end plate whose seat face is the old end plane X=194.4.
    Lip and end plate keep the exact old YZ outlines and fillets (R2 / R3),
    the old triangular window is cut through the thin end plate; only their
    thickness is reduced from the old solid 9.6 / 7.6 mm to the thin-wall
    2.4 mm (needed to keep the agreed 500-590 cm3 volume band);
  * shoe Z -30..16: 2.4 mm outer shell, two longitudinal M8 ribs at Y=-62/+92
    with a solid eye around each M8 channel, solid M6 bosses with a longitudinal
    seat rib, two solid foot bosses, two key tabs per key() in frame.py;
  * interfaces reproduced exactly from frame.py: M8 teardrop bores d9.6 at
    Z=-10, M6 teardrop bores d7 at Z=+3, four square-nut pockets
    10.6 x 32.2 x 5.3 (nut 10x10x5 at X=162/183, Y=118, Z=159..164, enters
    from the Y=+140 end face) with the d6.8 vertical clearance bore up to
    Z=183, and two blind foot pockets d8.4 x 14 from the bottom face.

Notes on the reference interfaces (frame.py):
  * The d18 "service" holes of frame.py line 217 are cut in the beam's top wall
    (cyl(x,118,258,18,5)); they are not post features.  The post keeps the
    corresponding d6.8 vertical clearance bore (cyl(xx,118,152,6.8,31)).
  * The M6 barrel pockets d10.6 x 24 live in the central base at X=+-120; the
    post carries the d7 through-bores (with teardrop roofs) for the M6x90 bolts.
  * The beam envelope + clearances is cut out of the box.  Checked outside
    this script against the reference STEP cad/m8/out/Beam_388.step:
    intersection = 0.000000000 mm3 for both posts (CadQuery 2.7 / OCP 7.8).
    The 0.4 mm gaps Y=98-97.6 and X=194.4-194 are the old lip/end gaps.

Measured with cad 0.11.32 / build123d 0.13.0 (cad run cad/t2c/posts.py):
  right post 581577.985 mm3, bbox 68 x 280 x 295 at X 134..202, Y +-140,
  Z -30..265; PETG 1.27 g/cm3 -> 738.6 g; left = mirror, same volume.
Run from the project root:  cad run cad/t2c/posts.py
"""
import math

import build123d as bd
from cad import model

# --------------------------------------------------------------------------
# datum, straight from frame.py / interfaces.md
# --------------------------------------------------------------------------
X_FRONT = 140.0          # front load-bearing face of the right post
X_REAR = 202.0           # rear (outer) face
X_KEY_TIP = 134.0        # key() tip: outer envelope starts here
Y_HALF = 140.0
Z_BOTTOM = -30.0
Z_BASE_TOP = 16.0        # top of the shoe / base of the tower
Z_TOP = 265.0
Z_CAP_UNDER = 262.0      # underside of the 3 mm top plate

T_TOWER = 1.6            # tower walls and diaphragms
T_SHOE = 2.4             # closed shoe shell and ribs
T_CAP = 3.0              # nominal top plate

TIES = (-62.0, 92.0)     # M8 axes: Y, Z=-10, through X
M6_Y = (-38.0, 65.0, 120.0)   # M6 axes: Y, Z=+3, through X
BEAM_Y = 118.0           # X-beam centre line
BEAM_X = (162.0, 183.0)  # right post: nut / screw columns
FOOT_X = 174.0
FOOT_Y = (-108.0, 115.0)

M8_D, M8_Z = 9.6, -10.0
M6_D, M6_Z = 7.0, 3.0
FOOT_D, FOOT_DEPTH = 8.4, 14.0

# frame.py: box(xx, 129, 158.7, 10.6, 32.2, 5.3) and cyl(xx,118,152,6.8,31)
NUT_POCKET = (10.6, 32.2, 5.3)   # dX, dY, dZ
NUT_POCKET_YC = 129.0
NUT_POCKET_Z0 = 158.7
NUT_BORE_D = 6.8
NUT_BORE_Z0, NUT_BORE_Z1 = 152.0, 183.0

COLOR = "#096764"        # PETG, frame.py colour['petg']
COLOR_LEFT = "#0c807b"   # frame.py colour['bright'] (used for 02/03 prints)


# --------------------------------------------------------------------------
# small geometry helpers (algebra mode)
# --------------------------------------------------------------------------
def slab(x0, x1, y0, y1, z0, z1):
    """Axis-aligned solid box from its bounds."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(
        x1 - x0, y1 - y0, z1 - z0
    )


def xcyl(x0, x1, y, z, r):
    """Cylinder along +X from x0 to x1."""
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rotation(0, 90, 0) * bd.Cylinder(
        r, x1 - x0
    )


def zcyl(x, y, z0, z1, r):
    """Cylinder along +Z."""
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def xroof(x0, x1, yy, zz, r):
    """Teardrop roof of a horizontal bore: triangle in YZ, extruded along X.

    Same construction as bore() in frame.py:
    a=r/sqrt(2), points (yy-a,zz+a),(yy+a,zz+a),(yy,zz+2a).
    """
    a = r / math.sqrt(2.0)
    pl = bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    tri = bd.Polygon((yy - a, zz + a), (yy + a, zz + a), (yy, zz + 2 * a), align=None)
    return bd.extrude(pl * tri, amount=x1 - x0)


def xprism(x0, x1, yz_points, r=0.0):
    """Prism along +X from a closed YZ polygon, optionally filleted on X-parallel edges.

    Same construction as prism('X', ...) in frame.py: points are (Y, Z).
    """
    pl = bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    face = pl * bd.Polygon(*yz_points, align=None)
    s = bd.extrude(face, amount=x1 - x0)
    if r:
        edges = [e for e in s.edges() if abs(e.tangent_at(0.5).X) > 0.99]
        s = s.fillet(r, edges)
    return s


def bore_area(r):
    """Area of circle(r) united with its 90-degree teardrop roof."""
    a = r / math.sqrt(2.0)
    circle = math.pi * r * r
    triangle = a * a                      # base 2a, height a
    cap = 0.5 * r * r * (math.pi / 2 - 1)  # circle segment above the chord
    return circle + triangle - cap


def key_solid(yy):
    """Pin of key() in frame.py: R2 fillet on the four vertical edges."""
    k = slab(X_KEY_TIP, 145.0, yy - 11.0, yy + 11.0, -30.0, 16.0)
    vertical = [e for e in k.edges() if abs(e.tangent_at(0.5).Z) > 0.99]
    assert len(vertical) == 4
    return k.fillet(2.0, vertical)


# --------------------------------------------------------------------------
# design parameters (the only free numbers of the redesign)
# --------------------------------------------------------------------------
# shoe: M8 line = 2.4 mm longitudinal rib + round eye around the teardrop bore
M8_RIB_T = 2.4
M8_EYE_R = 8.0            # eye d16: 3.2 mm wall around d9.6, 1.21 mm over teardrop apex
# shoe: M6 line = seat rib from the bottom skin + round sleeve around the bore
M6_RIB_T = 2.0
M6_SLEEVE_R = 6.0         # sleeve d12: 2.5 mm wall around d7, 1.05 mm over apex Z=7.950
# shoe: foot inserts sit in round pillars rising from the bottom skin
FOOT_BOSS_R = 7.0
FOOT_BOSS_TOP = -13.0     # floor above the 14 deep pocket is 3 mm
# shoe: little positive margins where a tool fuses into a neighbouring wall
FUSE = 0.5                # how far a rib runs into a wall/plate it joins

# tower: bosses carrying the square beam nuts (nut envelope from frame.py)
NUT_BOSS_DX = 8.0         # half width in X  -> 2.7 mm side walls around pocket
NUT_BOSS_Y0 = 111.0       # front face (pocket front is at Y=112.9)
NUT_BOSS_Y1 = 140.0       # reaches the outer end face (slot is cut through it)
NUT_BOSS_Z0 = 152.0       # bottom of the boss = start of the d6.8 bore
NUT_BOSS_Z1 = 168.0       # 4 mm of material above the nut pocket (164.0)

# tower: local thickening of the 3 mm top plate (Z 262..265), made downward
TOP_RIM_W = 5.0           # perimeter rim width inside the inner wall faces
TOP_RIM_T = 5.0           # total local thickness (3 mm cap + 2 mm rim)
TOP_WEB_W = 6.0           # cap strip over each diaphragm, centred on it
TOP_WEB_T = 4.0           # total local thickness over a diaphragm

# --------------------------------------------------------------------------
# X-beam seat, copied from frame.py lines 143-151 / 215-221.
# The aluminium beam (box X +-194, Y 98..138, Z 182..262, 3 mm wall, open ends)
# enters the right post through its front face X=140 and ends at X=194.
# It sits on the old "back" shelf Z=182, in front of the old "end" plate
# (X=194.4, 0.4 mm gap) and behind the old "lip" (Y=97.6, 0.4 mm gap).
# In the thin-wall post those three seats are restored locally and the beam
# envelope + clearances is cut out of the box; the bolted Al beam closes the
# opened section, as agreed with the lead.
# --------------------------------------------------------------------------
BEAM_Y0, BEAM_Y1, BEAM_Z0, BEAM_Z1 = 98.0, 138.0, 182.0, 262.0
BEAM_GAP = 0.4                       # lip and end plate stand off by 0.4 mm
# frame.py: end=prism('X',194.4,[(88,147),(140,147),(140,252),(128,265),(98,265),(88,255)],7.6,3)
# The outer profile and the seat face X=194.4 are kept exactly; in the thin-wall
# post the plate is 2.4 mm thick instead of the old solid 7.6 mm (the remaining
# 5.2 mm to the old outer face was solid cap material, not a seat surface).
END_X0, END_PTS, END_R = 194.4, ((88, 147), (140, 147), (140, 252), (128, 265), (98, 265), (88, 255)), 3.0
END_T = 2.4
# frame.py: lip=prism('X',178,[(88,145),(97.6,145),(97.6,263),(88,255)],24,2)
# Seat face Y=97.6 and the old X/Z outline are kept; the fin is 2.4 mm thick in Y
# (old solid lip was 9.6 mm wide, Y 88..97.6).
LIP_X0, LIP_PTS, LIP_R = 178.0, ((88, 145), (97.6, 145), (97.6, 263), (88, 255)), 2.0
LIP_T = 2.4
# frame.py: right.cut(window('X',194.4,[(97,193),(133,193),(125,244)],7.6,3))
END_WINDOW_PTS, END_WINDOW_R = ((97, 193), (133, 193), (125, 244)), 3.0
# bottom seat shelf reproducing the top of the old solid "back" at Z=182
SEAT_T = 1.6                         # shelf thickness (4 perimeters, like the walls)
SEAT_X0, SEAT_X1 = 141.0, 196.5      # runs from the front wall into the end plate
SEAT_Y0, SEAT_Y1 = 96.0, 140.0       # covers the whole beam sole plus fillet room


# --------------------------------------------------------------------------
# right post
# --------------------------------------------------------------------------
def _build_right():
    """Build the right (X>0) post; return (solid, stage-volume dict)."""
    diag = {}
    # ---- closed shell: outer envelope minus the shoe cavity and tower cavity
    outer = slab(X_FRONT, X_REAR, -Y_HALF, Y_HALF, Z_BOTTOM, Z_TOP)
    cavity_shoe = slab(
        X_FRONT + T_SHOE, X_REAR - T_SHOE, -(Y_HALF - T_SHOE), Y_HALF - T_SHOE,
        Z_BOTTOM + T_SHOE, Z_BASE_TOP + 0.5,
    )
    cavity_tower = slab(
        X_FRONT + T_TOWER, X_REAR - T_TOWER, -(Y_HALF - T_TOWER), Y_HALF - T_TOWER,
        Z_BASE_TOP, Z_CAP_UNDER,
    )
    body = outer - cavity_shoe - cavity_tower
    diag["shell 2.4 shoe + 1.6 tower + 3 cap"] = body.volume

    # ---- three XZ diaphragms, running into walls and cap for a good fuse
    for yy in TIES + (BEAM_Y,):
        body = body + slab(
            141.0, 201.0, yy - T_TOWER / 2, yy + T_TOWER / 2, 15.0, 263.0
        )
    diag["+ 3 diaphragms"] = body.volume

    # ---- two pins per key() (R2 plan corners), X 134..145, Z -30..16
    for yy in TIES:
        body = body + key_solid(yy)
    diag["+ 2 key tabs"] = body.volume

    # ---- shoe: the two ribs along the M8 axes, bottom skin to diaphragm
    for yy in TIES:
        body = body + slab(
            X_FRONT + FUSE, X_REAR - FUSE, yy - M8_RIB_T / 2, yy + M8_RIB_T / 2,
            Z_BOTTOM + T_SHOE - FUSE, Z_BASE_TOP + 1.0,
        )
        # eye (d16) around the bore, from front wall to rear face (flush)
        body = body + xcyl(X_FRONT + FUSE, X_REAR, yy, M8_Z, M8_EYE_R)
    diag["+ M8 ribs and eyes"] = body.volume

    # ---- shoe: M6 bosses = longitudinal seat rib + sleeve d12 around bore
    for yy in M6_Y:
        body = body + slab(
            X_FRONT + FUSE, X_REAR - FUSE, yy - M6_RIB_T / 2, yy + M6_RIB_T / 2,
            Z_BOTTOM + T_SHOE - FUSE, M6_Z + 1.0,
        )
        body = body + xcyl(X_FRONT + FUSE, X_REAR, yy, M6_Z, M6_SLEEVE_R)
    diag["+ M6 seat ribs and sleeves"] = body.volume

    # ---- shoe: foot pillars, bottom skin up to the floor of the pocket
    for yy in FOOT_Y:
        body = body + zcyl(FOOT_X, yy, Z_BOTTOM + T_SHOE - FUSE, FOOT_BOSS_TOP, FOOT_BOSS_R)
    diag["+ 2 foot bosses"] = body.volume

    # ---- tower: square-nut bosses (one per beam screw, nut enters from +Y)
    for xx in BEAM_X:
        body = body + slab(
            xx - NUT_BOSS_DX, xx + NUT_BOSS_DX, NUT_BOSS_Y0, NUT_BOSS_Y1,
            NUT_BOSS_Z0, NUT_BOSS_Z1,
        )
    diag["+ 4 nut bosses"] = body.volume

    # ---- tower: local thickening of the top plate
    # perimeter rim: inside the inner wall faces, total TOP_RIM_T (5 mm)
    inner_x0, inner_x1 = X_FRONT + T_TOWER, X_REAR - T_TOWER
    inner_y0, inner_y1 = -(Y_HALF - T_TOWER), Y_HALF - T_TOWER
    rim_z0 = Z_CAP_UNDER + T_CAP - TOP_RIM_T
    rim = slab(inner_x0, inner_x1, inner_y0, inner_y1, rim_z0, Z_CAP_UNDER + 0.2) - slab(
        inner_x0 + TOP_RIM_W, inner_x1 - TOP_RIM_W,
        inner_y0 + TOP_RIM_W, inner_y1 - TOP_RIM_W,
        rim_z0 - 1.0, Z_CAP_UNDER + 1.2,
    )
    body = body + rim
    # strips over the diaphragms, total TOP_WEB_T (4 mm)
    web_z0 = Z_CAP_UNDER + T_CAP - TOP_WEB_T
    for yy in TIES + (BEAM_Y,):
        body = body + slab(
            inner_x0 + TOP_RIM_W - 0.01, inner_x1 - TOP_RIM_W + 0.01,
            yy - TOP_WEB_W / 2, yy + TOP_WEB_W / 2, web_z0, Z_CAP_UNDER + 0.2,
        )
    diag["+ top local thickenings"] = body.volume

    # ---- beam seat: bottom shelf (old back top at Z=182), front lip and end plate
    body = body + slab(SEAT_X0, SEAT_X1, SEAT_Y0, SEAT_Y1, BEAM_Z0 - SEAT_T, BEAM_Z0)
    diag["+ beam sole shelf"] = body.volume
    # thin fin against the old lip seat face Y=97.6 (2.4 mm thick, X/Z outline old)
    lip = xprism(LIP_X0, X_REAR, LIP_PTS, LIP_R) & slab(
        LIP_X0, X_REAR, 97.6 - LIP_T, 97.7, 140.0, 270.0
    )
    body = body + lip
    diag["+ beam front lip"] = body.volume
    # thin end plate: old YZ outline and old seat face X=194.4, 2.4 mm thick
    body = body + xprism(END_X0, END_X0 + END_T, END_PTS, END_R)
    diag["+ beam end plate"] = body.volume

    # ================= cuts: all interfaces, exact frame.py values =========
    # beam nest: its outer envelope grown by the 0.4 mm lip/end gaps and open to
    # the front (-X).  Bottom Z=182 and top Z=262 stay as seat / ceiling planes.
    body = body - slab(
        132.0, END_X0, BEAM_Y0 - BEAM_GAP, BEAM_Y1 + BEAM_GAP, BEAM_Z0, BEAM_Z1
    )
    # frame.py window through the thin end plate only (the old 7.6 mm plate
    # needed a 9.6 mm deep tool; here it must not tunnel into the diaphragm
    # that stands behind the plate at Y=118)
    body = body - xprism(END_X0 - 0.2, END_X0 + END_T + 0.2, END_WINDOW_PTS, END_WINDOW_R)
    diag["beam nest cut (incl. window)"] = body.volume
    # M8 d9.6 through channels with teardrop roofs; tool overshoots both faces
    for yy in TIES:
        body = body - xcyl(132.5, 203.5, yy, M8_Z, M8_D / 2)
        body = body - xroof(132.5, 203.5, yy, M8_Z, M8_D / 2)
    # M6 d7 through channels with teardrop roofs
    for yy in M6_Y:
        body = body - xcyl(137.0, 204.0, yy, M6_Z, M6_D / 2)
        body = body - xroof(137.0, 204.0, yy, M6_Z, M6_D / 2)
    # foot insert pockets d8.4 x 14 from the bottom face
    for yy in FOOT_Y:
        body = body - zcyl(FOOT_X, yy, Z_BOTTOM - 1.0, Z_BOTTOM + FOOT_DEPTH, FOOT_D / 2)
    # beam nuts: insertion pocket from the Y=+140 end + d6.8 vertical bore
    for xx in BEAM_X:
        body = body - slab(
            xx - NUT_POCKET[0] / 2, xx + NUT_POCKET[0] / 2,
            NUT_POCKET_YC - NUT_POCKET[1] / 2, NUT_POCKET_YC + NUT_POCKET[1] / 2,
            NUT_POCKET_Z0, NUT_POCKET_Z0 + NUT_POCKET[2],
        )
        body = body - zcyl(xx, BEAM_Y, NUT_BORE_Z0 - 0.5, NUT_BORE_Z1 + 0.5, NUT_BORE_D / 2)
    diag["final right post"] = body.volume
    return body, diag


# --------------------------------------------------------------------------
# verification helpers
# --------------------------------------------------------------------------
def _ves(shape):
    """Volume of a boolean result (empty = 0)."""
    try:
        return float(shape.volume)
    except Exception:
        return 0.0


def _assert_clear(post, tool, what, tol=1e-4):
    v = _ves(post & tool)
    assert v <= tol, f"{what}: material found in clearance tool, {v:.4f} mm3"


def _assert_solid_at(post, pt, what):
    assert post.is_inside(pt), f"{what}: expected material at {pt}"


def _assert_void_at(post, pt, what):
    assert not post.is_inside(pt), f"{what}: unexpected material at {pt}"


def _check_interfaces(right):
    # ---------------------------------------------------------------- M8 ties
    for yy in TIES:
        for x in (134.5, 138.0, 141.0, 144.0, 150.0, 175.0, 199.0, 201.5):
            _assert_void_at(right, (x, yy, M8_Z), f"M8 Y={yy} bore axis")
        # bore wall at the right-hand face: the mouth is open at X=202
        _assert_void_at(right, (201.999, yy, M8_Z), f"M8 Y={yy} rear mouth")
        # teardrop: above the round hole, on the axis and near the roof apex
        _assert_void_at(right, (170.0, yy, M8_Z + 5.6), f"M8 Y={yy} teardrop roof")
        # solid eye around the bore (d16), also above the teardrop apex
        _assert_solid_at(right, (170.0, yy, M8_Z + 7.0), f"M8 Y={yy} eye top")
        _assert_solid_at(right, (170.0, yy, M8_Z - 7.0), f"M8 Y={yy} eye bottom")
        _assert_solid_at(right, (170.0, yy + 7.0, M8_Z), f"M8 Y={yy} eye side")
        _assert_clear(
            right, xcyl(132.5, 203.5, yy, M8_Z, M8_D / 2), f"M8 Y={yy} d9.6", 1e-3
        )
        _assert_clear(
            right, xroof(132.5, 203.5, yy, M8_Z, M8_D / 2), f"M8 Y={yy} teardrop", 1e-3
        )

    # ---------------------------------------------------------------- M6 bores
    for yy in M6_Y:
        for x in (141.0, 143.0, 160.0, 180.0, 199.9, 201.5):
            _assert_void_at(right, (x, yy, M6_Z), f"M6 Y={yy} bore axis")
        _assert_void_at(right, (201.999, yy, M6_Z), f"M6 Y={yy} rear mouth")
        _assert_void_at(right, (170.0, yy, M6_Z + 4.6), f"M6 Y={yy} teardrop roof")
        # solid sleeve d12 around the bore (radius 5 < 6, outside the d7+roof cut)
        _assert_solid_at(right, (170.0, yy, M6_Z + 5.0), f"M6 Y={yy} sleeve top")
        _assert_solid_at(right, (170.0, yy, M6_Z - 5.0), f"M6 Y={yy} sleeve bottom")
        _assert_solid_at(right, (170.0, yy + 5.0, M6_Z), f"M6 Y={yy} sleeve side")
        # seat rib down to the bottom skin
        _assert_solid_at(right, (160.0, yy, -20.0), f"M6 Y={yy} seat rib")
        _assert_void_at(right, (160.0, yy + 1.8, -20.0), f"M6 Y={yy} beside seat rib")
        _assert_clear(
            right, xcyl(137.0, 204.0, yy, M6_Z, M6_D / 2), f"M6 Y={yy} d7", 1e-3
        )
        _assert_clear(
            right, xroof(137.0, 204.0, yy, M6_Z, M6_D / 2), f"M6 Y={yy} teardrop", 1e-3
        )

    # ---------------------------------------------------------------- foot inserts
    for yy in FOOT_Y:
        for z in (-29.9, -25.0, -20.0, -16.2):
            _assert_void_at(right, (FOOT_X, yy, z), f"foot Y={yy} pocket axis")
        _assert_void_at(right, (FOOT_X, yy, -16.01), f"foot Y={yy} bottom of pocket")
        _assert_solid_at(right, (FOOT_X, yy, -15.0), f"foot Y={yy} floor above pocket")
        _assert_solid_at(right, (FOOT_X + 6.5, yy, -20.0), f"foot Y={yy} pillar +X")
        _assert_solid_at(right, (FOOT_X, yy + 6.5, -20.0), f"foot Y={yy} pillar +Y")
        _assert_void_at(right, (FOOT_X, yy - 9.0, -20.0), f"foot Y={yy} outside pillar")
        _assert_clear(
            right, zcyl(FOOT_X, yy, Z_BOTTOM - 0.5, Z_BOTTOM + FOOT_DEPTH - 0.05, FOOT_D / 2),
            f"foot Y={yy} d8.4 x 14", 1e-3,
        )

    # ---------------------------------------------------------------- beam nuts
    for xx in BEAM_X:
        nx, ny, nz = NUT_POCKET
        pocket = slab(
            xx - nx / 2, xx + nx / 2, NUT_POCKET_YC - ny / 2, NUT_POCKET_YC + ny / 2,
            NUT_POCKET_Z0, NUT_POCKET_Z0 + nz,
        )
        _assert_clear(right, pocket, f"nut X={xx} pocket")
        # nut 10x10x5 at X xx, Y 113..123, Z 159..164 fits inside the pocket
        nut = slab(xx - 5.0, xx + 5.0, 113.0, 123.0, 159.0, 164.0)
        assert (nut & pocket).volume > 0.999 * nut.volume
        for pt in ((xx, 118.0, 161.5), (xx, 113.2, 159.2), (xx, 122.8, 163.8)):
            _assert_void_at(right, pt, f"nut X={xx} envelope")
        # pocket is a channel to the Y=+140 face
        for y in (114.0, 124.0, 134.0, 139.2):
            _assert_void_at(right, (xx, y, 161.3), f"nut X={xx} insertion channel Y={y}")
        # d6.8 vertical clearance bore, Z 152..183 (tool overshoot 0.5 both ends)
        _assert_clear(
            right, zcyl(xx, BEAM_Y, NUT_BORE_Z0 - 0.5, NUT_BORE_Z1 + 0.5, NUT_BORE_D / 2),
            f"nut X={xx} d6.8 vertical bore", 1e-3,
        )
        for z in (152.5, 156.0, 166.0, 175.0, 183.2):
            _assert_void_at(right, (xx, BEAM_Y, z), f"nut X={xx} vertical bore Z={z}")
        # boss material: ceiling above pocket (clear of d6.8), floor below pocket,
        # both side walls and the front wall
        _assert_solid_at(right, (xx + 4.2, 128.0, 165.0), f"nut X={xx} boss ceiling")
        _assert_solid_at(right, (xx - 4.2, 128.0, 156.0), f"nut X={xx} boss floor")
        _assert_solid_at(right, (xx + 7.0, 128.0, 161.0), f"nut X={xx} boss side +X")
        _assert_solid_at(right, (xx - 7.0, 128.0, 161.0), f"nut X={xx} boss side -X")
        _assert_solid_at(right, (xx, 111.5, 161.0), f"nut X={xx} boss front")
        _assert_solid_at(right, (xx, 128.0, 166.0), f"nut X={xx} boss above pocket")
        _assert_void_at(right, (xx + 6.5, 111.0 - 2.0, 161.0), f"nut X={xx} outside boss")

    # ---------------------------------------------------------------- key tabs
    for yy in TIES:
        key = key_solid(yy)
        filled = right & key
        expected = key.volume - bore_area(M8_D / 2) * (145.0 - X_KEY_TIP)
        assert abs(filled.volume - expected) < 0.05, (
            f"key Y={yy}: material {filled.volume:.3f} mm3, expected {expected:.3f}"
        )
        # tab reaches its tip X=134 outside the shoe box, with R2 corners
        _assert_solid_at(right, (134.5, yy, 5.0), f"key Y={yy} tip")
        _assert_void_at(right, (134.2, yy - 10.8, 5.0), f"key Y={yy} R2 corner")
        _assert_solid_at(right, (136.0, yy - 9.5, 5.0), f"key Y={yy} beside R2 corner")

    # ---------------------------------------------------------------- beam seat
    # Clearance tool actually cut in _build_right (beam envelope + 0.4 mm on
    # the lip side and rear side, open to -X, bottom Z=182 and top Z=262).
    nest = slab(132.0, END_X0, BEAM_Y0 - BEAM_GAP, BEAM_Y1 + BEAM_GAP, BEAM_Z0, BEAM_Z1)
    win = xprism(END_X0 - 0.2, END_X0 + END_T + 0.2, END_WINDOW_PTS, END_WINDOW_R)

    # the old aluminium beam X -194..194, Y 98..138, Z 182..262 may not touch
    # the PETG: its whole outer envelope inside the right post must be empty
    beam_env = slab(X_KEY_TIP, 194.0, BEAM_Y0, BEAM_Y1, BEAM_Z0, BEAM_Z1)
    v = _ves(right & beam_env)
    assert v <= 1e-3, f"beam envelope X134..194 is not clear: {v:.4f} mm3"
    _assert_clear(right, nest, "beam nest X<=194.4,Y97.6..138.4,Z182..262", 1e-3)
    # 0.4 mm gaps: front face of beam at Y=98 vs lip face Y=97.6;
    # end face of beam at X=194 vs end-plate face X=194.4
    _assert_void_at(right, (180.0, 97.65, 200.0), "0.35 mm gap in front of beam")
    _assert_void_at(right, (194.2, 110.0, 200.0), "0.2 mm gap behind beam end")
    # front lip: 2.4 mm fin, seat face at the old Y=97.6, old X/Z outline
    _assert_solid_at(right, (180.0, 97.5, 200.0), "beam lip seat face Y=97.6")
    _assert_solid_at(right, (180.0, 96.0, 200.0), "beam lip body")
    _assert_solid_at(right, (199.0, 96.0, 220.0), "beam lip runs to the old X=202")
    _assert_void_at(right, (180.0, 94.5, 200.0), "cavity in front of thin lip")
    # end plate: 2.4 mm wall, seat face at the old X=194.4, old YZ outline
    _assert_solid_at(right, (195.0, 110.0, 245.0), "beam end plate X=194.4..196.8")
    _assert_solid_at(right, (195.0, 110.0, 170.0), "beam end plate below window")
    _assert_solid_at(right, (195.6, 130.0, 180.0), "beam end plate lower rear corner")
    _assert_solid_at(right, (196.5, 135.0, 180.0), "beam end plate body")
    _assert_void_at(right, (197.5, 110.0, 200.0), "cavity behind thin end plate")
    # old frame.py window through the thin end plate
    _assert_void_at(right, (195.5, 115.0, 200.0), "beam end-plate window")
    _assert_solid_at(right, (195.5, 105.0, 220.0), "beam end plate around window")
    # bottom shelf: old back top at Z=182, 1.6 mm thick
    _assert_solid_at(right, (170.0, 100.0, 181.0), "beam sole shelf")
    _assert_solid_at(right, (190.0, 130.0, 181.0), "beam sole shelf near end")
    _assert_solid_at(right, (144.0, 104.0, 181.0), "beam sole shelf at front wall")
    _assert_void_at(right, (170.0, 100.0, 178.0), "hollow under sole shelf")
    _assert_void_at(right, (190.0, 130.0, 179.0), "hollow under sole shelf near end")
    # top plate still caps the post over the beam (beam top touches Z=262)
    _assert_solid_at(right, (170.0, 110.0, 263.5), "top plate over the beam")
    _assert_void_at(right, (170.0, 110.0, 261.5), "beam envelope under top plate")

    # ---------------------------------------------------------------- shell proof
    # front face X=140..141.6: solid full height above the shoe, except the
    # agreed beam opening Y97.6..138.4, Z182..262 (beam closes that section)
    front = slab(X_FRONT, X_FRONT + T_TOWER, -Y_HALF, Y_HALF, Z_BASE_TOP, Z_TOP)
    exp = front - nest
    v = _ves(right & front)
    assert abs(v - exp.volume) < 0.05, f"front face: {v} vs expected {exp.volume}"
    # rear/outer face X=200.4..202: solid full height above the shoe, no windows
    rear = slab(X_REAR - T_TOWER, X_REAR, -Y_HALF, Y_HALF, Z_BASE_TOP, Z_TOP)
    v = _ves(right & rear)
    assert abs(v - rear.volume) < 0.05, f"rear face not solid: {v} vs {rear.volume}"
    # end wall Y=-140 (1.6): solid
    end_m = slab(X_FRONT, X_REAR, -Y_HALF, -Y_HALF + T_TOWER, Z_BASE_TOP, Z_TOP)
    v = _ves(right & end_m)
    assert abs(v - end_m.volume) < 0.05, f"end wall Y=-140: {v} vs {end_m.volume}"
    # end wall Y=+140: solid except the two nut insertion slots cut through it
    end_p = slab(X_FRONT, X_REAR, Y_HALF - T_TOWER, Y_HALF, Z_BASE_TOP, Z_TOP)
    exp = end_p
    for xx in BEAM_X:
        slot = slab(xx - NUT_POCKET[0] / 2, xx + NUT_POCKET[0] / 2,
                    Y_HALF - T_TOWER - 0.1, Y_HALF + 1.0, NUT_POCKET_Z0,
                    NUT_POCKET_Z0 + NUT_POCKET[2])
        exp = exp - slot
    v = _ves(right & end_p)
    assert abs(v - exp.volume) < 0.05, f"end wall Y=+140: {v} vs {exp.volume}"
    # diaphragm at each tie axis: full 1.6 mm plate between the walls
    for yy in TIES:
        s = slab(X_FRONT + T_TOWER, X_REAR - T_TOWER, yy - T_TOWER / 2, yy + T_TOWER / 2,
                 Z_BASE_TOP, Z_CAP_UNDER)
        v = _ves(right & s)
        assert abs(v - s.volume) < 0.05, f"diaphragm Y={yy}: {v} vs {s.volume}"
    # diaphragm at the beam centre: full 1.6 mm plate below the seat shelf
    # (Z 16..182); above Z=182 the beam nest opens it, and the nut pockets /
    # d6.8 bores and the end-plate window tool pass through it.
    s = slab(X_FRONT + T_TOWER, X_REAR - T_TOWER, BEAM_Y - T_TOWER / 2, BEAM_Y + T_TOWER / 2,
             Z_BASE_TOP, Z_CAP_UNDER)
    exp = s
    for xx in BEAM_X:
        exp = exp - slab(xx - NUT_POCKET[0] / 2, xx + NUT_POCKET[0] / 2,
                         BEAM_Y - T_TOWER, BEAM_Y + T_TOWER, NUT_POCKET_Z0,
                         NUT_POCKET_Z0 + NUT_POCKET[2])
        exp = exp - zcyl(xx, BEAM_Y, NUT_BORE_Z0 - 0.5, NUT_BORE_Z1 + 0.5, NUT_BORE_D / 2)
    exp = exp - nest - win
    v = _ves(right & s)
    assert abs(v - exp.volume) < 0.1, f"diaphragm Y=118: {v} vs {exp.volume}"
    # the diaphragm must stay solid below the seat shelf up to Z=182
    _assert_solid_at(right, (170.0, 118.0, 180.0), "diaphragm Y=118 below seat shelf")

    # hollow, 0 % infill: tower and shoe interiors are empty away from webs
    for pt in ((170.0, 0.0, 100.0), (170.0, 30.0, 200.0), (170.0, -100.0, 200.0),
               (170.0, 130.0, 200.0), (170.0, 0.0, 0.0), (170.0, 0.0, -10.0)):
        _assert_void_at(right, pt, "hollow interior sample")


# --------------------------------------------------------------------------
# @model
# --------------------------------------------------------------------------
@model
def posts():
    """PCB160 t2c side posts: right + mirrored left, with build-time checks."""
    right, diag = _build_right()
    right.label = "post_right"
    right.color = COLOR

    bb = right.bounding_box()
    assert right.is_valid, "right post is not a valid B-rep"
    assert len(right.solids()) == 1, f"right post has {len(right.solids())} solids"
    for got, want, name in (
        (bb.min.X, 134.0, "min X"), (bb.max.X, 202.0, "max X"),
        (bb.min.Y, -140.0, "min Y"), (bb.max.Y, 140.0, "max Y"),
        (bb.min.Z, -30.0, "min Z"), (bb.max.Z, 265.0, "max Z"),
    ):
        assert abs(got - want) < 1e-4, f"right post {name} = {got:.6f}, expected {want}"

    vr = right.volume
    assert 500_000.0 <= vr <= 590_000.0, f"right post volume {vr:.1f} outside 500000..590000"
    _check_interfaces(right)

    left = bd.mirror(right, about=bd.Plane.YZ)
    left.label = "post_left"
    left.color = COLOR_LEFT
    bl = left.bounding_box()
    assert left.is_valid and len(left.solids()) == 1
    for got, want, name in (
        (bl.min.X, -202.0, "min X"), (bl.max.X, -134.0, "max X"),
        (bl.min.Y, -140.0, "min Y"), (bl.max.Y, 140.0, "max Y"),
        (bl.min.Z, -30.0, "min Z"), (bl.max.Z, 265.0, "max Z"),
    ):
        assert abs(got - want) < 1e-4, f"left post {name} = {got:.6f}, expected {want}"
    vl = left.volume
    assert abs(vl - vr) < 1e-3, f"mirror volume differs: {vl} vs {vr}"
    assert 500_000.0 <= vl <= 590_000.0

    for tag, v in diag.items():
        print(f"[posts] {tag}: {v:.1f} mm3")
    mass = vr / 1000.0 * 1.27
    print(f"[posts] right volume {vr:.3f} mm3, mass @1.27 g/cm3 {mass:.1f} g")
    print(f"[posts] right bbox X {bb.min.X:.4f}..{bb.max.X:.4f} "
          f"Y {bb.min.Y:.4f}..{bb.max.Y:.4f} Z {bb.min.Z:.4f}..{bb.max.Z:.4f}")
    print(f"[posts] extents {bb.max.X-bb.min.X:.4f} x {bb.max.Y-bb.min.Y:.4f} x {bb.max.Z-bb.min.Z:.4f}")
    print(f"[posts] left  volume {vl:.3f} mm3, mass @1.27 g/cm3 {vl / 1000.0 * 1.27:.1f} g, "
          f"bbox X {bl.min.X:.4f}..{bl.max.X:.4f}")
    return bd.Compound(children=[right, left])


if __name__ == "__main__":
    posts()
