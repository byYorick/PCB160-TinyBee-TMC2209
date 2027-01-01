"""PCB160 R01 M8 redesign · base = closed thin-walled monocoque box (build123d).

Accepted design: cad/t2c/frame-redesign.md ("Основание").  Exact interface
coordinates come from the CadQuery reference cad/m8/frame.py (`base`, `key()`,
`bore()`).  Units mm, +Z up, XY origin on the spindle axis / base centre.

Wall schedule (the "0 % infill, 4 perimeters" monocoque):
  * top deck    Z +14.4 … +16.0   (1.6 mm, confirmed by lead), full 280 x 280
  * bottom plate Z −30.0 … −28.4  (1.6 mm), full 280 x 280
  * side beams  X = ±140, 2.4 mm thick, full height; locally 8 mm at the
                tenon slots / M8 mouths (full-height pads) and at the M6
                mouths (Ø20 collars around the Ø7 teardrop clearance bores)
  * front/rear walls Y = ±140, 1.6 mm, full height
  * 2 M8 webs at Y = −62, +92: rib 2.4 mm + full-length sleeve around the
                teardrop channel Ø9.6 at Z = −10.  The sleeve is the 0.95 mm
                equal-wall offset of the teardrop bore; its round lower part
                is Ø11.5 (Ø11.5 OD / Ø9.6 ID, wall 0.95).  A plain Ø11.5
                cylinder cannot contain the 45° roof (apex at r·√2 = 6.788 >
                5.75) and would leave 0.025 mm knife-edge slivers where the
                roof cuts the sleeve — rejected by FDM DFM.  The offset
                profile is the teardrop-adapted Ø11.5 sleeve.
  * ribs at Y = ±122 (full), Y = ±39 (short, from X = ±72 to the side beam)
                and Y = 0 : 1.6 mm
  * local 2.4 mm plate bosses around the 8 rail M5 holes (Ø16) and the
                4 drive M5 holes (Ø14)
  * 6 M6 barrel pockets Ø10.6 x 23 deep (Z −7 … +16) centred at X = ±120,
    Y = −38 / +65 / +120; each lives in a Ø16 boss hanging from the deck
    down to the pocket floor Z = −7
  * the M6 Ø7 clearance bore runs along X at Y = −38 and Y = +120 straight
    through the ribs at Y = −39 and Y = +122.  Wherever that happens the
    bore is enclosed in a Ø12 reinforcing tube from X = ±110 into the 8 mm
    mouth collar (to X = ±133); without it the bore breaks out through the
    1.6 mm rib faces and leaves 0.33 mm knife-edge wedges.
  * button mount (117, −100): a Ø38 cup from the bottom plate to the deck
    carries the original frame.py seat — Ø34 counterbore from below up to
    Z = +11 and Ø22.5 through above it.  The cup wall is 2 mm around the
    Ø34 recess and 7.75 mm around the Ø22.5 bore; the seat annulus at
    Z = +11 is preserved exactly (Ø22.5 inner / Ø34 outer).  Ø38 keeps
    1.6 mm clear of the side beam (Ø40 left a 0.6 mm slit — DFM gap warning).

Horizontal printed bores (M8 Ø9.6 and the M6 Ø7 clearance bores) keep the
45° teardrop roof of the reference `bore()` so FDM printing needs no support.

Run from the project root:   cad run cad/t2c/base.py
"""
import math
import time

import build123d as bd
from cad import model

# --------------------------------------------------------------------------- #
#  Envelope and wall schedule
# --------------------------------------------------------------------------- #
X_LIM = 140.0
Y_LIM = 140.0
Z_BOT = -30.0
Z_TOP = 16.0
DECK_T = 1.6                     # lead: deck is 1.6 mm (4 perimeters)
PLATE_T = 1.6
DECK_BOT = Z_TOP - DECK_T        # +14.4
PLATE_TOP = Z_BOT + PLATE_T      # -28.4
SIDE_T = 2.4                     # side beams X = ±140
END_T = 1.6                      # front/rear walls Y = ±140
M8_RIB_T = 2.4                   # M8 webs: rib thickness
RIB_T = 1.6                      # other ribs
PLATE_BOSS_T = 2.4               # local plate thickness under M5 / drive
PLATE_BOSS_TOP = Z_TOP - PLATE_BOSS_T        # +13.6
PLATE_BOSS_BOT = Z_BOT + PLATE_BOSS_T        # -27.6
LABEL = "01_Base"
COLOR = "#096764"                # PETG teal of the R01 frame palette

# --------------------------------------------------------------------------- #
#  Exact interfaces (cad/m8/frame.py)
# --------------------------------------------------------------------------- #
TIES = (-62.0, 92.0)                       # M8 rods: Y, Z = -10
SCREWS = (-38.0, 65.0, 120.0)              # M6 barrels: Y, thread Z = +3
RAIL_Y = (-122.0, -39.0, 39.0, 122.0)      # through M5 rail holes at X = ±72
RAIL_X = 72.0
DRIVE = ((18.0, -128.0), (26.0, 115.0))    # ±X M5 drive holes
M8_D = 9.6
M8_Z = -10.0
M6_POCKET_D = 10.6
M6_POCKET_FLOOR = -7.0                     # 16 - (-7) = 23 deep
M6_BORE_D = 7.0
M6_Z = 3.0
M5_D = 5.6
BUTTON_XY = (117.0, -100.0)
BUTTON_D_SMALL = 22.5
BUTTON_D_LARGE = 34.0
BUTTON_SMALL_Z0 = -31.0
BUTTON_SMALL_Z1 = 17.0
BUTTON_LARGE_Z0 = -31.0
BUTTON_LARGE_Z1 = 11.0
KEY_GAP = 0.30                             # tenon/slot clearance
KEY_HALF_W = 11.0
KEY_ROOT_X = 134.0
KEY_TIP_X = 145.0
KEY_FILLET = 2.0
M8_BORE_X = (-141.0, 141.0)                # reference cut range
M6_BORE_X = (110.0, 141.0)                 # reference cut range

# --------------------------------------------------------------------------- #
#  Local reinforcements (dimensions chosen for this thin-wall revision)
# --------------------------------------------------------------------------- #
SLEEVE_D = 11.5                  # M8 sleeve OD (round part) around the Ø9.6 channel
SLEEVE_WALL = (SLEEVE_D - M8_D) / 2.0   # 0.95 mm uniform wall (teardrop offset)
SLEEVE_OVERLAP = 0.2             # sleeve ends run into the side beams
M6_BOSS_D = 12.0                 # tube around the Ø7 bore where it crosses a rib
M6_BOSS_X0 = 110.0               # inner end (frame.py bore starts at X=110)
M6_BOSS_X1 = 133.0               # runs 1 mm into the 8 mm collar (X 132…140)
M6_BOSS_YY = (-38.0, 120.0)      # mouths whose bore passes through a rib
SIDE_PAD_T = 8.0                 # local side-beam thickness at slots / M8 mouths
SIDE_PAD_HALF_Y = 15.0           # full-height pad half-width around a tie
M6_PAD_D = 20.0                  # collar at the M6 mouths (wall locally 8 mm)
BARREL_BOSS_D = 16.0             # hanging boss around an M6 barrel pocket
RAIL_BOSS_D = 16.0               # plate boss around a rail M5 hole
DRIVE_BOSS_D = 14.0              # plate boss around a drive M5 hole
BUTTON_BOSS_D = 38.0             # button cup OD around the Ø34/Ø22.5 seat
AREA = math.pi / 4.0


# --------------------------------------------------------------------------- #
#  Primitives
# --------------------------------------------------------------------------- #
def _box(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from bounds (mm)."""
    return bd.Pos((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0) * bd.Box(
        x1 - x0, y1 - y0, z1 - z0
    )


def _cyl_z(x, y, z0, z1, d):
    """Cylinder along +Z from z0 to z1, axis at (x, y)."""
    return bd.Pos(x, y, (z0 + z1) / 2.0) * bd.Cylinder(d / 2.0, z1 - z0)


def _cyl_x(x0, x1, y, z, d):
    """Cylinder along +X from x0 to x1, axis at (y, z)."""
    return bd.Pos((x0 + x1) / 2.0, y, z) * bd.Cylinder(
        d / 2.0, x1 - x0, rotation=(0, 90, 0)
    )


def _roof_x(x0, x1, y, z, d):
    """45° teardrop roof of the reference `bore()`: triangle in the YZ plane
    with its base corners on the circle (at z + r/sqrt(2)) and the apex at
    z + r*sqrt(2), extruded along X from x0 to x1."""
    a = d / 2.0 / math.sqrt(2.0)
    wire = bd.Wire.make_polygon(
        [(x0, y - a, z + a), (x0, y + a, z + a), (x0, y, z + 2.0 * a)],
        close=True,
    )
    return bd.extrude(bd.Face(wire), amount=x1 - x0, dir=(1, 0, 0))


def _teardrop_x(x0, x1, y, z, d):
    """Reference bore(): circle of diameter d + 45° teardrop roof, along +X."""
    return (_cyl_x(x0, x1, y, z, d) + _roof_x(x0, x1, y, z, d)).clean()


def _teardrop_sleeve_x(x0, x1, y, z, d, wall):
    """Solid equal-wall sleeve around a bore() teardrop, extruded along X.

    Profile = 2D outward offset (Kind.ARC) of the Ød circle + 45° roof
    triangle in the local XY plane, placed so local X -> global Y and
    local Y -> global Z at (y, z).  The round lower part has diameter
    d + 2*wall (= 11.5 for d=9.6, wall=0.95), the roof apex is rounded
    R=wall; the wall thickness normal to every face is exactly `wall`.
    """
    r = d / 2.0
    a = r / math.sqrt(2.0)
    inner = bd.Circle(r) + bd.Polygon((-a, a), (a, a), (0.0, 2.0 * a))
    outer = bd.offset(inner, amount=wall, kind=bd.Kind.ARC)
    plane = bd.Plane(origin=(x0, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return bd.extrude(plane * outer, amount=x1 - x0, dir=(1, 0, 0))


def _key_prism(yy, slot):
    """Exact plan shape of frame.py `key(yy, slot)`: a rounded rectangle
    X 134-g … 145, Y yy ± (11+g), round corners r = 2+g on the root side.

    slot=False reproduces the post tenon (g = 0, Z -30 … +16);
    slot=True  reproduces the base notch (g = 0.30, Z -31 … +17).
    """
    g = KEY_GAP if slot else 0.0
    x_in = KEY_ROOT_X - g
    half = KEY_HALF_W + g
    z0, z1 = (-31.0, 17.0) if slot else (Z_BOT, Z_TOP)
    r = KEY_FILLET + g
    prism = _box(x_in, KEY_TIP_X, yy - half, yy + half, z0, z1)
    edges = [
        e
        for e in prism.edges().filter_by(bd.Axis.Z)
        if abs(e.center().X - x_in) < 1e-6
    ]
    assert len(edges) == 2, f"key: expected 2 root edges, got {len(edges)}"
    return bd.fillet(edges, radius=r)


def _teardrop_area(d):
    """Area of the union `circle of diameter d + 45° roof triangle` (bore()).

    The triangle base (2a, a = r/sqrt(2)) lies on the circle, its tip is at
    r*sqrt(2).  The triangle overlaps the circle cap above z = r/sqrt(2) by
    pi*r^2/4 - a^2, hence the union is
        pi*r^2 + a^2 - (pi*r^2/4 - a^2) = r^2 * (1 + 3*pi/4).
    """
    r = d / 2.0
    return r * r * (1.0 + 3.0 * math.pi / 4.0)


# --------------------------------------------------------------------------- #
#  Solid model
# --------------------------------------------------------------------------- #
@model
def base():
    t0 = time.time()

    def stamp(msg):
        print(f"[base {time.time() - t0:6.1f}s] {msg}", flush=True)

    # ---------------- thin shell: plates, end walls, side beams -------------
    outer = _box(-X_LIM, X_LIM, -Y_LIM, Y_LIM, Z_BOT, Z_TOP)
    cavity = _box(
        -(X_LIM - SIDE_T), X_LIM - SIDE_T,
        -(Y_LIM - END_T), Y_LIM - END_T,
        PLATE_TOP, DECK_BOT,
    )
    shell = outer - cavity
    assert len(shell.solids()) == 1, "thin shell must be one solid"
    stamp(f"shell V={shell.volume:.1f}")

    inner_x = X_LIM - SIDE_T          # 137.6
    overlap = 0.4                     # buried inside the plates / side beams

    adds = []

    # ---------------- ribs (plates normal to Y) ----------------------------
    def rib(y, thick, x0=-inner_x, x1=inner_x):
        return _box(x0, x1, y - thick / 2.0, y + thick / 2.0,
                    PLATE_TOP - overlap, DECK_BOT + overlap)

    for yy in TIES:                                   # M8 webs, 2.4 mm
        adds.append(rib(yy, M8_RIB_T))
    for yy in (-122.0, 122.0):                        # full profile ribs
        adds.append(rib(yy, RIB_T))
    for yy in (-39.0, 39.0):                          # short profile ribs
        adds.append(rib(yy, RIB_T, -inner_x, -RAIL_X))
        adds.append(rib(yy, RIB_T, RAIL_X, inner_x))
    adds.append(rib(0.0, RIB_T))                      # middle rib

    # ---------------- M8 sleeves around the Ø9.6 teardrop channels ----------
    # Equal-wall (0.95 mm) offset profile of the teardrop; round part Ø11.5.
    sleeve_x = inner_x + SLEEVE_OVERLAP
    for yy in TIES:
        adds.append(_teardrop_sleeve_x(-sleeve_x, sleeve_x, yy, M8_Z, M8_D,
                                       SLEEVE_WALL))

    # ---------------- side beams locally 8 mm thick -------------------------
    # Full-height pads at both tie positions (tenon slots + M8 mouths).
    for sx in (-1.0, 1.0):
        for yy in TIES:
            xa, xb = sorted((sx * (X_LIM - SIDE_PAD_T), sx * X_LIM))
            adds.append(_box(xa, xb, yy - SIDE_PAD_HALF_Y, yy + SIDE_PAD_HALF_Y,
                             Z_BOT, Z_TOP))
    # Ø20 collars around the M6 mouths: the beam is 8 mm thick there.
    for sx in (-1.0, 1.0):
        for yy in SCREWS:
            xa, xb = sorted((sx * (X_LIM - SIDE_PAD_T), sx * X_LIM))
            adds.append(_cyl_x(xa, xb, yy, M6_Z, M6_PAD_D))

    # ------------- Ø12 tubes around the M6 bores that cross ribs ------------
    for sx in (-1.0, 1.0):
        for yy in M6_BOSS_YY:
            xa, xb = sorted((sx * M6_BOSS_X0, sx * M6_BOSS_X1))
            adds.append(_cyl_x(xa, xb, yy, M6_Z, M6_BOSS_D))

    # ---------------- local plate bosses 2.4 mm under M5 / drive -----------
    rail_xy = [(sx * RAIL_X, yy) for sx in (-1.0, 1.0) for yy in RAIL_Y]
    drive_xy = [(sx * x, y) for sx in (-1.0, 1.0) for x, y in DRIVE]
    for (x, y), d in [(p, RAIL_BOSS_D) for p in rail_xy] + \
                     [(p, DRIVE_BOSS_D) for p in drive_xy]:
        adds.append(_cyl_z(x, y, PLATE_BOSS_TOP, Z_TOP, d))       # under the deck
        adds.append(_cyl_z(x, y, Z_BOT, PLATE_BOSS_BOT, d))       # on the plate

    # ---------------- M6 barrel bosses hanging from the deck ---------------
    barrel_xy = [(sx * 120.0, yy) for sx in (-1.0, 1.0) for yy in SCREWS]
    for x, y in barrel_xy:
        adds.append(_cyl_z(x, y, M6_POCKET_FLOOR, DECK_BOT + overlap,
                           BARREL_BOSS_D))

    # ---------------- button mounting cup Ø38 at (117, -100) ----------------
    # Gives the Ø34 counterbore a real 2 mm wall and the original Z=+11 seat
    # annulus between Ø22.5 and Ø34 (frame.py cuts below stay unchanged).
    adds.append(_cyl_z(BUTTON_XY[0], BUTTON_XY[1], Z_BOT, DECK_BOT + overlap,
                       BUTTON_BOSS_D))

    stamp(f"additive features: {len(adds)}")
    body = shell + adds
    stamp(f"fused V={body.volume:.1f}, solids={len(body.solids())}")
    assert len(body.solids()) == 1, "fuse did not produce one solid"

    # ======================================================================= #
    #  CUTS — every interface exactly where frame.py puts it
    # ======================================================================= #
    cuts = []

    # ---------------- M8 channels Ø9.6 with 45° teardrop roof ---------------
    for yy in TIES:
        cuts.append(_teardrop_x(M8_BORE_X[0], M8_BORE_X[1], yy, M8_Z, M8_D))

    # ---------------- M6 barrel pockets Ø10.6, depth 23 ---------------------
    for x, y in barrel_xy:
        cuts.append(_cyl_z(x, y, M6_POCKET_FLOOR, Z_TOP + 1.0, M6_POCKET_D))

    # ---------------- M6 side clearance bores Ø7 with teardrop roof ---------
    for sx in (-1.0, 1.0):
        xa, xb = sorted((sx * M6_BORE_X[0], sx * M6_BORE_X[1]))
        for yy in SCREWS:
            cuts.append(_teardrop_x(xa, xb, yy, M6_Z, M6_BORE_D))

    # ---------------- M5 through holes Ø5.6 (rails + drive) -----------------
    for x, y in rail_xy + drive_xy:
        cuts.append(_cyl_z(x, y, Z_BOT - 1.0, Z_TOP + 1.0, M5_D))

    # ---------------- tenon slots, frame.py key(yy, slot=True) -------------
    for sx in (-1.0, 1.0):
        for yy in TIES:
            slot = _key_prism(yy, slot=True)
            if sx < 0:
                slot = bd.mirror(slot, about=bd.Plane.YZ)
            cuts.append(slot)

    # ---------------- button recess (117, -100) Ø22.5 / Ø34 ----------------
    bx, by = BUTTON_XY
    cuts.append(_cyl_z(bx, by, BUTTON_SMALL_Z0, BUTTON_SMALL_Z1, BUTTON_D_SMALL))
    cuts.append(_cyl_z(bx, by, BUTTON_LARGE_Z0, BUTTON_LARGE_Z1, BUTTON_D_LARGE))

    stamp(f"cuts: {len(cuts)}")
    result = body - cuts
    result = result.clean()
    stamp(f"cut V={result.volume:.1f}, solids={len(result.solids())}")

    # ======================================================================= #
    #  ASSERTS
    # ======================================================================= #
    assert result.is_valid, "result is not a valid B-rep"
    solids = result.solids()
    assert len(solids) == 1, f"expected one watertight solid, got {len(solids)}"

    bb = result.bounding_box()
    size = bb.size
    vol = float(result.volume)
    tol = 1e-4
    assert abs(bb.min.X + 140.0) < tol and abs(bb.max.X - 140.0) < tol, bb
    assert abs(bb.min.Y + 140.0) < tol and abs(bb.max.Y - 140.0) < tol, bb
    assert abs(bb.min.Z + 30.0) < tol and abs(bb.max.Z - 16.0) < tol, bb
    assert abs(size.X - 280.0) < tol and abs(size.Y - 280.0) < tol
    assert abs(size.Z - 46.0) < tol
    assert 420000.0 <= vol <= 520000.0, f"volume {vol:.1f} outside 420000..520000"

    # --- probes: intersections of the finished solid with gauges -----------
    checks = []

    def common(probe, what):
        r = result & probe
        v = 0.0 if r is None else float(r.volume)
        # the engine's captured stdout is ASCII: write diameters as "D"
        checks.append((what.replace("\u00d8", "D"), v))
        return v

    def clear(probe, what):
        v = common(probe, what)
        assert v < 2e-3, f"{what}: expected void, intersection {v:.4f} mm3"
        return v

    def material(probe, expected, what, atol=0.05):
        v = common(probe, what)
        assert abs(v - expected) < atol, \
            f"{what}: intersection {v:.4f}, expected {expected:.4f} mm3"
        return v

    def gauge_volume(d, dd, length):
        """Annular material expected between a d bore and a d+dd gauge."""
        return AREA * ((d + dd) ** 2 - d ** 2) * length

    # ---- M8: Ø9.6 teardrop along X, webs at Y = -62 / +92, Z = -10 --------
    for yy in TIES:
        small = _teardrop_x(-141.0, 141.0, yy, M8_Z, M8_D - 0.05)
        v = common(small, f"M8 Y={yy:+.0f}: clear teardrop d=9.55")
        assert v < 4e-3, f"M8 channel Y={yy} is obstructed: {v:.4f} mm3"
        # gauge: Ø9.7 teardrop only across the 2.4 mm web slab.
        # Material found inside it = ring between the d=9.6 hole and d=9.7.
        big = _teardrop_x(-M8_RIB_T / 2.0, M8_RIB_T / 2.0, yy, M8_Z, M8_D + 0.1)
        exp = (_teardrop_area(M8_D + 0.1) - _teardrop_area(M8_D)) * M8_RIB_T
        material(big, exp, f"M8 Y={yy:+.0f}: Ø9.6+0.1 gauge at web", atol=0.02)
        # Sleeve Ø11.5 wall: a Ø0.6 pin along the channel at radius 5.2 from
        # the axis (dY=+1.8, dZ=-4.879) lies outside the Ø9.6 circle, outside
        # the 2.4 mm rib (|dY| >= 1.5) and inside the Ø11.5 sleeve (<= 5.5).
        pin_y = yy + 1.8
        pin_z = M8_Z - math.sqrt(5.2 ** 2 - 1.8 ** 2)
        pin = _cyl_x(20.0, 120.0, pin_y, pin_z, 0.6)
        material(pin, math.pi * 0.3 ** 2 * 100.0,
                 f"M8 Y={yy:+.0f}: sleeve Ø11.5 wall present along channel",
                 atol=0.02)
        # Roof-side sleeve wall: a Ø0.4 pin along the channel at dY=+2.0,
        # dZ=+5.5 lies between the 45° roof face (half-width 1.288 there)
        # and the offset sleeve face (half-width 2.632) -> material.
        roof_pin = _cyl_x(20.0, 120.0, yy + 2.0, M8_Z + 5.5, 0.4)
        material(roof_pin, math.pi * 0.2 ** 2 * 100.0,
                 f"M8 Y={yy:+.0f}: teardrop sleeve roof wall present", atol=0.02)

    # ---- M6 barrel pockets: Ø10.6, Z -7 … +16 (23 deep), at X=±120 --------
    for x, y in barrel_xy:
        # Ø10.55 probe from the pocket floor to above the deck must be void
        clear(_cyl_z(x, y, M6_POCKET_FLOOR + 0.05, Z_TOP + 0.5, M6_POCKET_D - 0.05),
              f"M6 pocket ({x:+.0f},{y:+.0f}): clear Ø10.55 x 23")
        # Ø10.7 gauge: the boss around the pocket is material.  The horizontal
        # M6 teardrop (Z −0.5 … +7.95) legitimately crosses the boss, so the
        # annulus is gauged in two bands clear of it: floor band and deck band.
        for za, zb, band in ((M6_POCKET_FLOOR + 0.05, -0.7, "floor band"),
                             (8.2, Z_TOP - 0.1, "deck band")):
            g = _cyl_z(x, y, za, zb, M6_POCKET_D + 0.1)
            exp = gauge_volume(M6_POCKET_D, 0.1, zb - za)
            material(g, exp,
                     f"M6 pocket ({x:+.0f},{y:+.0f}): Ø10.6+0.1 gauge, {band}",
                     atol=0.05)
        # boss wall continuous over the full height: a Ø1 pin at radius 6.0
        # from the pocket axis (inside boss Ø16, outside pocket Ø10.6 and
        # outside the Ø7 teardrop which reaches only 4.95 above its axis).
        pin = _cyl_z(x, y + 6.0, M6_POCKET_FLOOR + 0.5, DECK_BOT - 0.5, 1.0)
        material(pin, math.pi * 0.5 ** 2 * (DECK_BOT - 0.5 - M6_POCKET_FLOOR - 0.5),
                 f"M6 pocket ({x:+.0f},{y:+.0f}): Ø16 boss wall at r=6.0", atol=0.02)
        # the real barrel Ø10 x 20 (Z -7 … +13) must fit
        clear(_cyl_z(x, y, M6_POCKET_FLOOR + 0.02, 13.0 - 0.02, 10.0),
              f"M6 pocket ({x:+.0f},{y:+.0f}): barrel Ø10 x 20 fits")

    # ---- M6 side bores Ø7 teardrop at Z=+3, through the 8 mm mouth --------
    for sx in (-1.0, 1.0):
        for yy in SCREWS:
            xa, xb = sorted((sx * M6_BORE_X[0], sx * M6_BORE_X[1]))
            small = _teardrop_x(xa, xb, yy, M6_Z, M6_BORE_D - 0.05)
            v = common(small, f"M6 bore Y={yy:+.0f} side {sx:+.0f}: clear Ø6.95")
            assert v < 2e-3, f"M6 side bore ({sx:+.0f},{yy}) obstructed: {v:.4f} mm3"
            # gauge inside the Ø20 collar, 8 mm long (X 132 -> 140)
            xg0, xg1 = sorted((sx * (X_LIM - SIDE_PAD_T), sx * X_LIM))
            big = _teardrop_x(xg0, xg1, yy, M6_Z, M6_BORE_D + 0.1)
            exp = (_teardrop_area(M6_BORE_D + 0.1) - _teardrop_area(M6_BORE_D)) \
                * SIDE_PAD_T
            material(big, exp,
                     f"M6 bore Y={yy:+.0f} side {sx:+.0f}: Ø7+0.1 gauge in 8 mm collar",
                     atol=0.05)

    # ---- Ø12 reinforcing tubes around the M6 bores that cross ribs ---------
    for sx in (-1.0, 1.0):
        for yy in M6_BOSS_YY:
            # pin between the tube inner end (|X|=110) and the barrel pocket
            # (which removes |X| 114.7 … 125.3 on the bore line): |X| 110.5…114
            xa, xb = sorted((sx * (M6_BOSS_X0 + 0.5), sx * 114.0))
            pin = _cyl_x(xa, xb, yy, M6_Z + 5.5, 0.4)
            material(pin, math.pi * 0.2 ** 2 * (xb - xa),
                     f"M6 tube Y={yy:+.0f} side {sx:+.0f}: Ø12 wall above teardrop",
                     atol=0.01)

    # ---- M5 through holes Ø5.6 (rails + drive) -----------------------------
    for x, y in rail_xy + drive_xy:
        clear(_cyl_z(x, y, Z_BOT - 0.5, Z_TOP + 0.5, M5_D - 0.05),
              f"M5 ({x:+.0f},{y:+.0f}): clear Ø5.55 through")
        # gauge: Ø5.7 cylinder inside the bottom plate/boss: material found is
        # the annulus between Ø5.6 and Ø5.7 over the 0.9 mm slab.
        g = _cyl_z(x, y, Z_BOT + 0.1, Z_BOT + 1.0, M5_D + 0.1)
        exp = gauge_volume(M5_D, 0.1, 0.9)
        material(g, exp, f"M5 ({x:+.0f},{y:+.0f}): Ø5.6+0.1 gauge", atol=0.03)

    # ---- button mount (117, -100): Ø40 cup, Ø34 counterbore to Z=+11,
    # ---- Ø22.5 through the seat and the deck -------------------------------
    bx, by = BUTTON_XY
    # Ø22.5 through the whole cup: from just above the seat (Z=11) to the top
    clear(_cyl_z(bx, by, BUTTON_LARGE_Z1 + 0.05, Z_TOP + 0.5, BUTTON_D_SMALL - 0.05),
          "button: Ø22.45 clear through the seat boss and deck")
    material(_cyl_z(bx, by, DECK_BOT + 0.15, Z_TOP - 0.1, BUTTON_D_SMALL + 0.1),
             gauge_volume(BUTTON_D_SMALL, 0.1, DECK_T - 0.25),
             "button: Ø22.5+0.1 gauge in the deck", atol=0.05)
    # Ø34 counterbore is open from the bottom plate all the way up to Z=+11
    clear(_cyl_z(bx, by, Z_BOT - 0.1, BUTTON_LARGE_Z1 - 0.05, BUTTON_D_LARGE - 0.2),
          "button: Ø33.8 counterbore open from bottom up to Z=+11")
    clear(_cyl_z(bx, by, Z_BOT + 0.1, PLATE_TOP + 0.5, BUTTON_D_LARGE - 0.1),
          "button: Ø33.9 clear through the bottom plate")
    material(_cyl_z(bx, by, Z_BOT + 0.15, PLATE_TOP - 0.1, BUTTON_D_LARGE + 0.1),
             gauge_volume(BUTTON_D_LARGE, 0.1, PLATE_T - 0.25),
             "button: Ø34+0.1 gauge in the bottom plate", atol=0.05)
    # Ø34 cup wall: gauge Ø37 between Z=-29.8 and Z=+10.8 -> annulus material
    cup_z0, cup_z1 = Z_BOT + 0.2, BUTTON_LARGE_Z1 - 0.2
    material(_cyl_z(bx, by, cup_z0, cup_z1, 37.0),
             AREA * (37.0 ** 2 - BUTTON_D_LARGE ** 2) * (cup_z1 - cup_z0),
             "button: Ø34 cup wall Ø34..Ø37 up to Z=+11", atol=0.1)
    # Seat annulus at Z=+11: gauge Ø37 just above the seat, from Z=11.15 to
    # Z=14.2 -> material is the ring between Ø22.5 and Ø37.
    seat_z0, seat_z1 = BUTTON_LARGE_Z1 + 0.15, DECK_BOT - 0.2
    material(_cyl_z(bx, by, seat_z0, seat_z1, 37.0),
             AREA * (37.0 ** 2 - BUTTON_D_SMALL ** 2) * (seat_z1 - seat_z0),
             "button: seat annulus Ø22.5..Ø37 above Z=+11", atol=0.1)

    # ---- tenon slots: the post key must enter with 0.30 mm clearance -------
    for sx in (-1.0, 1.0):
        for yy in TIES:
            tenon = _key_prism(yy, slot=False)
            if sx < 0:
                tenon = bd.mirror(tenon, about=bd.Plane.YZ)
            v = common(tenon, f"tenon Y={yy:+.0f} side {sx:+.0f}: no interference")
            assert v < 2e-3, f"tenon at Y={yy} side {sx:+.0f} collides: {v:.4f} mm3"
            # open void of the notch (inside the straight part, clear of fillets)
            xa, xb = sorted((sx * 134.2, sx * 139.3))
            void = _box(xa, xb, yy - 8.0, yy + 8.0, PLATE_TOP + 0.5, DECK_BOT - 0.5)
            clear(void, f"slot Y={yy:+.0f} side {sx:+.0f}: open notch")
            # material behind the slot root: pad from |X|=132 to 133.7.
            # Sample above the M8 teardrop (roof apex Z = -3.212) so the
            # probe volume is plain pad material.
            xa, xb = sorted((sx * 132.2, sx * 133.5))
            back = _box(xa, xb, yy - 8.0, yy + 8.0, -2.0, DECK_BOT - 0.5)
            material(back, 1.3 * 16.0 * (DECK_BOT - 0.5 - (-2.0)),
                     f"slot Y={yy:+.0f} side {sx:+.0f}: 8 mm pad behind slot",
                     atol=0.05)

    # ---- solid skin / rib spot checks (to prove the wall schedule) ---------
    # deck and plate are solid full 280 x 280: midpoint of a rib-free bay
    material(_box(-10.0, 10.0, 10.0, 30.0, DECK_BOT + 0.2, Z_TOP - 0.1),
             20.0 * 20.0 * (DECK_T - 0.3), "deck skin 1.6 mm solid")
    material(_box(-10.0, 10.0, 10.0, 30.0, Z_BOT + 0.1, PLATE_TOP - 0.2),
             20.0 * 20.0 * (PLATE_T - 0.3), "bottom skin 1.6 mm solid")
    # side beam wall between features (Y=+20, Z=0)
    material(_box(X_LIM - SIDE_T + 0.05, X_LIM - 0.05, 15.0, 25.0, -2.0, 2.0),
             (SIDE_T - 0.1) * 10.0 * 4.0, "side beam 2.4 mm solid")
    # front wall 1.6 mm at Y=-140 (bay at X=-30…-20)
    material(_box(-30.0, -20.0, -Y_LIM + 0.05, -Y_LIM + END_T - 0.05, -2.0, 2.0),
             10.0 * (END_T - 0.1) * 4.0, "front wall 1.6 mm solid")
    # material in the bay between ribs is void (open bay X=0..40, Y=10..30)
    clear(_box(0.0, 40.0, 10.0, 30.0, -5.0, 5.0), "open bay is empty (0 % infill)")

    # ---- report ------------------------------------------------------------
    mass_g = vol * 1.27 / 1000.0         # PETG 1.27 g/cm3 -> g per mm3 / 1000
    print(f"BASE bbox: X {bb.min.X:.4f}..{bb.max.X:.4f}  "
          f"Y {bb.min.Y:.4f}..{bb.max.Y:.4f}  "
          f"Z {bb.min.Z:.4f}..{bb.max.Z:.4f} mm")
    print(f"BASE size: {size.X:.4f} x {size.Y:.4f} x {size.Z:.4f} mm")
    print(f"BASE volume: {vol:.1f} mm3 = {vol / 1000.0:.2f} cm3")
    print(f"BASE mass: {mass_g:.1f} g (PETG 1.27 g/cm3)")
    print(f"BASE solids: {len(solids)}, valid: {result.is_valid}, "
          f"faces: {len(result.faces())}")
    print(f"BASE probes passed: {len(checks)}")
    for what, v in checks:
        print(f"  probe {v:12.4f} mm3  {what}")

    result.label = LABEL
    result.color = COLOR
    return result


if __name__ == "__main__":
    base()
