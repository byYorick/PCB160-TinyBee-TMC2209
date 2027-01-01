"""PCB160 R01 M8 -> t2c: full printed frame (base + two posts) for viewing.

Composes the two already-built part models into one assembly. Units mm, +Z up,
assembly datum: XY centre of the base, bottom Z=-30.
"""
import build123d as bd
from cad import model

from base import base
from posts import posts


@model
def frame():
    b = base().shape
    b.label = "01_Base"
    p = posts().shape
    p.label = "posts"
    return bd.Compound(children=[b, p], label="frame")


if __name__ == "__main__":
    frame()
