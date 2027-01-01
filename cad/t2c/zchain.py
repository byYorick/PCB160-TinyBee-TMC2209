"""PCB160 R01 M8 · compact-Z depth chain, rebuilt with build123d (text-to-cad).

Recreates the 98 mm budget between the X-beam face (Y=98) and the spindle axis
(Y=0) from cad/interfaces.md, and asserts it. Units mm, +Z up.
"""
import build123d as bd
from cad import model

# name, depth along Y, colour  (from cad/interfaces.md "Компактная ось Z")
CHAIN = [
    ("rail_x", 13, "#8796AB"),   # 98 -> 85
    ("back_plate", 10, "#11786F"),  # 85 -> 75
    ("z_body", 32, "#245A77"),   # 75 -> 43
    ("slide", 6, "#B84126"),     # 43 -> 37
    ("front_plate", 6, "#125E5C"),  # 37 -> 31
    ("overhang", 31, "#EBB555"),  # 31 -> 0
]

BEAM_FACE = 98.0


def z_chain_body():
    parts = []
    y = BEAM_FACE
    for name, depth, color in CHAIN:
        box = bd.Pos(0, y - depth / 2, 0) * bd.Box(20, depth, 20)
        box.label = name
        box.color = color
        parts.append(box)
        y -= depth

    # Check: the chain must land exactly on the spindle axis.
    assert abs(y) < 1e-6, f"chain ends at Y={y}, expected 0 (spindle axis)"
    assert sum(d for _, d, _ in CHAIN) == BEAM_FACE
    return bd.Compound(children=parts)


@model
def z_chain():
    return z_chain_body()


if __name__ == "__main__":
    z_chain()
