#!/usr/bin/env python3
"""Generate R2018 DXF construction drawings and PNG previews for a living room.

Outputs four paired DXF + PNG deliverables:
  - living_room_mep.dxf / .png
  - living_room_tiling.dxf / .png
  - living_room_ceiling.dxf / .png
  - living_room_elevations.dxf / .png

Each DXF is validated with ``doc.audit()`` to ensure zero errors.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Iterable

import ezdxf
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

STANDARD_LAYERS: list[tuple[str, int, str]] = [
    ("A-WALL", 7, "Continuous"),
    ("A-FURN", 8, "Continuous"),
    ("E-LITE", 2, "Continuous"),
    ("E-POWR", 1, "Continuous"),
    ("E-DATA", 4, "Continuous"),
    ("P-SANR", 5, "Continuous"),
    ("A-CEIL", 6, "DASHED"),
    ("A-ANNO-DIMS", 3, "Continuous"),
    ("A-FLOR-PATT", 9, "Continuous"),
    ("A-ANNO-TEXT", 7, "Continuous"),
    ("A-ANNO-TTLB", 7, "Continuous"),
]


def setup_document() -> ezdxf.document.Drawing:
    """Create an R2018 DXF document in millimeters with standard layers, styles, and blocks."""
    doc = ezdxf.new("R2018", setup=True)
    doc.units = ezdxf.units.MM

    for name, color, linetype in STANDARD_LAYERS:
        lt = linetype if linetype in doc.linetypes else "Continuous"
        if name not in doc.layers:
            doc.layers.add(name, color=color, linetype=lt)

    if "ARCH_TXT" not in doc.styles:
        doc.styles.add("ARCH_TXT", font="Arial.ttf")

    if "ARCH_DIM" not in doc.dimstyles:
        dimstyle = doc.dimstyles.add("ARCH_DIM")
        dimstyle.dxf.dimtxt = 85
        dimstyle.dxf.dimasz = 55
        dimstyle.dxf.dimexo = 35
        dimstyle.dxf.dimexe = 55
        dimstyle.dxf.dimgap = 25
        dimstyle.dxf.dimdec = 0
        dimstyle.dxf.dimtad = 1
        dimstyle.dxf.dimclrd = 3
        dimstyle.dxf.dimclre = 3
        dimstyle.dxf.dimclrt = 3

    _register_blocks(doc)
    return doc


def _register_blocks(doc: ezdxf.document.Drawing) -> None:
    """Register reusable MEP, lighting, and annotation symbol blocks."""
    # Power outlet symbol (E-POWR)
    b_powr = doc.blocks.new(name="SYM_POWR_OUTLET")
    b_powr.add_circle((0, 0), radius=55, dxfattribs={"layer": "E-POWR"})
    b_powr.add_line((-55, 0), (55, 0), dxfattribs={"layer": "E-POWR"})
    b_powr.add_line((0, 0), (0, 85), dxfattribs={"layer": "E-POWR"})

    # Data / TV RJ45 outlet symbol (E-DATA)
    b_data = doc.blocks.new(name="SYM_DATA_RJ45")
    b_data.add_lwpolyline(
        [(-50, -40), (50, -40), (0, 55), (-50, -40)],
        dxfattribs={"layer": "E-DATA"},
    )

    # Lighting switch symbol (E-LITE)
    b_sw = doc.blocks.new(name="SYM_SWITCH_2G")
    b_sw.add_circle((0, 0), radius=45, dxfattribs={"layer": "E-LITE"})
    b_sw.add_line((32, 32), (95, 95), dxfattribs={"layer": "E-LITE"})
    b_sw.add_line((95, 95), (125, 65), dxfattribs={"layer": "E-LITE"})

    # Recessed downlight (E-LITE)
    b_dl = doc.blocks.new(name="SYM_DOWNLIGHT")
    b_dl.add_circle((0, 0), radius=65, dxfattribs={"layer": "E-LITE"})
    b_dl.add_line((-46, -46), (46, 46), dxfattribs={"layer": "E-LITE"})
    b_dl.add_line((-46, 46), (46, -46), dxfattribs={"layer": "E-LITE"})

    # Central pendant / chandelier (E-LITE)
    b_pend = doc.blocks.new(name="SYM_PENDANT")
    b_pend.add_circle((0, 0), radius=140, dxfattribs={"layer": "E-LITE"})
    b_pend.add_circle((0, 0), radius=70, dxfattribs={"layer": "E-LITE"})
    b_pend.add_line((-140, 0), (140, 0), dxfattribs={"layer": "E-LITE"})
    b_pend.add_line((0, -140), (0, 140), dxfattribs={"layer": "E-LITE"})

    # Sanitary / AC condensate drain (P-SANR)
    b_sanr = doc.blocks.new(name="SYM_SANR_DRAIN")
    b_sanr.add_lwpolyline(
        [(-55, -55), (55, -55), (55, 55), (-55, 55), (-55, -55)],
        dxfattribs={"layer": "P-SANR"},
    )
    b_sanr.add_circle((0, 0), radius=35, dxfattribs={"layer": "P-SANR"})

    # Tiling start datum (A-ANNO-DIMS)
    b_tile = doc.blocks.new(name="SYM_TILE_START")
    b_tile.add_circle((0, 0), radius=70, dxfattribs={"layer": "A-ANNO-DIMS"})
    b_tile.add_line((0, 0), (180, 0), dxfattribs={"layer": "A-ANNO-DIMS"})
    b_tile.add_line((0, 0), (0, 180), dxfattribs={"layer": "A-ANNO-DIMS"})


def add_text(
    msp: ezdxf.layouts.Modelspace,
    content: str,
    pos: tuple[float, float],
    height: float = 85,
    layer: str = "A-ANNO-TEXT",
    rotation: float = 0.0,
) -> None:
    """Place a single-line CAD text label."""
    msp.add_text(
        content,
        height=height,
        dxfattribs={
            "layer": layer,
            "style": "ARCH_TXT",
            "insert": pos,
            "rotation": rotation,
        },
    )


def add_dim_chain_h(
    msp: ezdxf.layouts.Modelspace,
    y_base: float,
    xs: Iterable[float],
    offset: float,
    layer: str = "A-ANNO-DIMS",
) -> None:
    """Render a continuous horizontal dimension chain across consecutive X coordinates."""
    pts = list(xs)
    for x1, x2 in zip(pts, pts[1:]):
        if math.isclose(x1, x2, abs_tol=1e-3):
            continue
        dim = msp.add_linear_dim(
            base=(0, y_base + offset),
            p1=(x1, y_base),
            p2=(x2, y_base),
            angle=0,
            dimstyle="ARCH_DIM",
            dxfattribs={"layer": layer},
        )
        dim.render()


def add_dim_chain_v(
    msp: ezdxf.layouts.Modelspace,
    x_base: float,
    ys: Iterable[float],
    offset: float,
    layer: str = "A-ANNO-DIMS",
) -> None:
    """Render a continuous vertical dimension chain across consecutive Y coordinates."""
    pts = list(ys)
    for y1, y2 in zip(pts, pts[1:]):
        if math.isclose(y1, y2, abs_tol=1e-3):
            continue
        dim = msp.add_linear_dim(
            base=(x_base + offset, 0),
            p1=(x_base, y1),
            p2=(x_base, y2),
            angle=90,
            dimstyle="ARCH_DIM",
            dxfattribs={"layer": layer},
        )
        dim.render()


def draw_room_shell(
    msp: ezdxf.layouts.Modelspace,
    width: float,
    depth: float,
    wall_t: float = 200.0,
) -> tuple[float, float, float, float]:
    """Draw double-line room walls with a south entry door and north balcony window.

    Returns (door_x1, door_x2, win_x1, win_x2).
    """
    door_w = min(900.0, width * 0.25)
    door_x1 = 250.0
    door_x2 = door_x1 + door_w

    win_w = min(2400.0, width * 0.6)
    win_x1 = (width - win_w) / 2.0
    win_x2 = win_x1 + win_w

    # Inner room boundary segments (with door & window gaps)
    # West wall
    msp.add_line((0, 0), (0, depth), dxfattribs={"layer": "A-WALL"})
    # East wall
    msp.add_line((width, 0), (width, depth), dxfattribs={"layer": "A-WALL"})
    # South wall (split by entry door)
    msp.add_line((0, 0), (door_x1, 0), dxfattribs={"layer": "A-WALL"})
    msp.add_line((door_x2, 0), (width, 0), dxfattribs={"layer": "A-WALL"})
    # North wall (split by balcony/window)
    msp.add_line((0, depth), (win_x1, depth), dxfattribs={"layer": "A-WALL"})
    msp.add_line((win_x2, depth), (width, depth), dxfattribs={"layer": "A-WALL"})

    # Outer wall boundary
    msp.add_line((-wall_t, -wall_t), (-wall_t, depth + wall_t), dxfattribs={"layer": "A-WALL"})
    msp.add_line((width + wall_t, -wall_t), (width + wall_t, depth + wall_t), dxfattribs={"layer": "A-WALL"})
    msp.add_line((-wall_t, -wall_t), (door_x1, -wall_t), dxfattribs={"layer": "A-WALL"})
    msp.add_line((door_x2, -wall_t), (width + wall_t, -wall_t), dxfattribs={"layer": "A-WALL"})
    msp.add_line((-wall_t, depth + wall_t), (win_x1, depth + wall_t), dxfattribs={"layer": "A-WALL"})
    msp.add_line((win_x2, depth + wall_t), (width + wall_t, depth + wall_t), dxfattribs={"layer": "A-WALL"})

    # Jambs + window glazing lines
    for x in (door_x1, door_x2):
        msp.add_line((x, -wall_t), (x, 0), dxfattribs={"layer": "A-WALL"})
    for x in (win_x1, win_x2):
        msp.add_line((x, depth), (x, depth + wall_t), dxfattribs={"layer": "A-WALL"})
    msp.add_line((win_x1, depth + wall_t * 0.4), (win_x2, depth + wall_t * 0.4), dxfattribs={"layer": "A-WALL"})
    msp.add_line((win_x1, depth + wall_t * 0.6), (win_x2, depth + wall_t * 0.6), dxfattribs={"layer": "A-WALL"})

    # Entry door leaf + swing arc
    msp.add_line((door_x1, 0), (door_x1, door_w), dxfattribs={"layer": "A-WALL"})
    msp.add_arc((door_x1, 0), radius=door_w, start_angle=0, end_angle=90, dxfattribs={"layer": "A-WALL"})

    return door_x1, door_x2, win_x1, win_x2


def draw_rect(
    msp: ezdxf.layouts.Modelspace,
    x: float,
    y: float,
    w: float,
    h: float,
    layer: str,
) -> None:
    """Draw a closed axis-aligned rectangle as an LWPolyline."""
    msp.add_lwpolyline(
        [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)],
        dxfattribs={"layer": layer},
    )


def draw_furniture_plan(
    msp: ezdxf.layouts.Modelspace,
    width: float,
    depth: float,
) -> dict[str, tuple[float, float, float, float]]:
    """Draw living room furniture footprints and return bounding boxes."""
    # TV Console on West wall (x=0)
    tv_w, tv_d = 420.0, min(2400.0, depth * 0.48)
    tv_y = (depth - tv_d) / 2.0
    draw_rect(msp, 0, tv_y, tv_w, tv_d, "A-FURN")

    # Straight Sofa on East wall (x=width)
    sofa_d, sofa_l = 950.0, min(2600.0, depth * 0.52)
    sofa_x = width - sofa_d
    sofa_y = (depth - sofa_l) / 2.0
    draw_rect(msp, sofa_x, sofa_y, sofa_d, sofa_l, "A-FURN")
    # Sofa back & armrest lines
    draw_rect(msp, width - 220.0, sofa_y, 220.0, sofa_l, "A-FURN")

    # Coffee Table centered in conversation zone
    ct_w, ct_l = 700.0, 1200.0
    ct_x = (width - ct_w) / 2.0 - 120.0
    ct_y = (depth - ct_l) / 2.0
    draw_rect(msp, ct_x, ct_y, ct_w, ct_l, "A-FURN")

    # Accent Lounge Chair near north-west/center
    ch_s = 760.0
    ch_x = width * 0.42
    ch_y = sofa_y + sofa_l + 280.0
    if ch_y + ch_s < depth - 200.0:
        draw_rect(msp, ch_x, ch_y, ch_s, ch_s, "A-FURN")

    return {
        "tv": (0, tv_y, tv_w, tv_d),
        "sofa": (sofa_x, sofa_y, sofa_d, sofa_l),
        "table": (ct_x, ct_y, ct_w, ct_l),
    }


def add_title_block(
    msp: ezdxf.layouts.Modelspace,
    sheet_no: str,
    title: str,
    dims_label: str,
    x: float,
    y: float,
    box_w: float,
) -> None:
    """Draw a compact CAD title strip below the drawing."""
    box_h = 360.0
    draw_rect(msp, x, y, box_w, box_h, "A-ANNO-TTLB")
    msp.add_line((x + 650, y), (x + 650, y + box_h), dxfattribs={"layer": "A-ANNO-TTLB"})
    add_text(msp, sheet_no, (x + 80, y + 130), height=110, layer="A-ANNO-TTLB")
    add_text(msp, title, (x + 740, y + 185), height=110, layer="A-ANNO-TTLB")
    add_text(msp, dims_label, (x + 740, y + 55), height=75, layer="A-ANNO-TEXT")


def build_mep_plan(width: float, depth: float, height: float) -> ezdxf.document.Drawing:
    """Build Drawing 1: Living Room MEP & Power/Data/Lighting Switch Plan."""
    doc = setup_document()
    msp = doc.modelspace()
    door_x1, door_x2, win_x1, win_x2 = draw_room_shell(msp, width, depth)
    furn = draw_furniture_plan(msp, width, depth)
    _, tv_y, _, tv_d = furn["tv"]
    _, sofa_y, _, sofa_l = furn["sofa"]

    # TV Wall MEP cluster (West wall, x=0)
    tv_mid = tv_y + tv_d / 2.0
    powr_xs_y = [tv_mid - 450, tv_mid + 450]
    for py in powr_xs_y:
        msp.add_blockref("SYM_POWR_OUTLET", (90, py), dxfattribs={"layer": "E-POWR", "rotation": -90})
        add_text(msp, "220V H=350", (180, py - 30), height=65, layer="E-POWR")

    msp.add_blockref("SYM_DATA_RJ45", (90, tv_mid), dxfattribs={"layer": "E-DATA", "rotation": -90})
    add_text(msp, "RJ45/HDMI H=350", (180, tv_mid - 30), height=65, layer="E-DATA")

    # Sofa flanking outlets (East wall, x=width)
    for sy in (sofa_y - 180, sofa_y + sofa_l + 180):
        msp.add_blockref("SYM_POWR_OUTLET", (width - 90, sy), dxfattribs={"layer": "E-POWR", "rotation": 90})
        add_text(msp, "220V+USB H=350", (width - 950, sy - 30), height=65, layer="E-POWR")

    # Entry 2-gang switch beside door
    sw_x = door_x2 + 160
    msp.add_blockref("SYM_SWITCH_2G", (sw_x, 90), dxfattribs={"layer": "E-LITE"})
    add_text(msp, "2G-SW H=1300", (sw_x + 120, 70), height=65, layer="E-LITE")

    # AC power + condensate drain near north-east corner
    ac_x = width - 220
    ac_y = depth - 120
    msp.add_blockref("SYM_POWR_OUTLET", (ac_x, ac_y), dxfattribs={"layer": "E-POWR", "rotation": 180})
    add_text(msp, "AC-16A H=2200", (ac_x - 820, ac_y - 90), height=65, layer="E-POWR")
    msp.add_blockref("SYM_SANR_DRAIN", (width - 110, depth - 320), dxfattribs={"layer": "P-SANR"})
    add_text(msp, "AC-DRAIN", (width - 680, depth - 350), height=65, layer="P-SANR")

    # Continuous dimension chains
    add_dim_chain_h(msp, depth + 200, [0, win_x1, win_x2, width], offset=320)
    add_dim_chain_h(msp, -200, [0, door_x1, door_x2, width], offset=-320)
    add_dim_chain_v(msp, -200, [0, tv_mid - 450, tv_mid, tv_mid + 450, depth], offset=-360)
    add_dim_chain_v(msp, width + 200, [0, sofa_y, sofa_y + sofa_l, depth], offset=360)

    add_title_block(
        msp,
        "CAD-01",
        "LIVING ROOM MEP & ELECTRICAL PLAN",
        f"ROOM: {int(width)} x {int(depth)} x H{int(height)} mm | UNITS: MM",
        -200,
        -1050,
        width + 400,
    )
    return doc


def build_tiling_plan(width: float, depth: float, height: float) -> ezdxf.document.Drawing:
    """Build Drawing 2: Living Room Floor Tiling Layout (800x800mm Porcelain)."""
    doc = setup_document()
    msp = doc.modelspace()
    draw_room_shell(msp, width, depth)

    tile_size = 800.0
    # Draw tile grid lines inside room
    x = tile_size
    while x < width:
        msp.add_line((x, 0), (x, depth), dxfattribs={"layer": "A-FLOR-PATT"})
        x += tile_size
    y = tile_size
    while y < depth:
        msp.add_line((0, y), (width, y), dxfattribs={"layer": "A-FLOR-PATT"})
        y += tile_size

    # Start datum at (0, 0) inner corner
    msp.add_blockref("SYM_TILE_START", (0, 0), dxfattribs={"layer": "A-ANNO-DIMS"})
    add_text(msp, "START DATUM (0,0)", (120, 210), height=70, layer="A-ANNO-DIMS")
    add_text(
        msp,
        "800x800mm PORCELAIN TILE | 2mm EPOXY GROUT",
        (width * 0.22, depth * 0.52),
        height=85,
        layer="A-ANNO-TEXT",
    )

    # Modular tile dimension chains
    xs = [i * tile_size for i in range(int(width // tile_size) + 1)]
    if xs[-1] < width:
        xs.append(width)
    ys = [i * tile_size for i in range(int(depth // tile_size) + 1)]
    if ys[-1] < depth:
        ys.append(depth)

    add_dim_chain_h(msp, depth + 200, xs, offset=320)
    add_dim_chain_v(msp, width + 200, ys, offset=360)

    add_title_block(
        msp,
        "CAD-02",
        "LIVING ROOM FLOOR TILING PLAN",
        f"TILE: 800x800 mm | ROOM: {int(width)} x {int(depth)} mm",
        -200,
        -880,
        width + 400,
    )
    return doc


def build_ceiling_plan(width: float, depth: float, height: float) -> ezdxf.document.Drawing:
    """Build Drawing 3: Living Room Reflected Ceiling Plan (RCP)."""
    doc = setup_document()
    msp = doc.modelspace()
    draw_room_shell(msp, width, depth)

    # Perimeter dropped soffit (500mm wide, curtain pelmet 250mm on north window wall)
    soffit = 500.0
    pelmet_y = depth - 250.0
    draw_rect(msp, soffit, soffit, width - 2 * soffit, depth - 2 * soffit, "A-CEIL")
    msp.add_line((0, pelmet_y), (width, pelmet_y), dxfattribs={"layer": "A-CEIL"})
    add_text(msp, "CURTAIN PELMET W=250", (width * 0.34, depth - 160), height=70, layer="A-CEIL")
    add_text(msp, f"MAIN CEILING H={int(height)}", (width * 0.32, depth * 0.56), height=80, layer="A-ANNO-TEXT")

    # Central pendant
    cx, cy = width / 2.0, depth / 2.0
    msp.add_blockref("SYM_PENDANT", (cx, cy), dxfattribs={"layer": "E-LITE"})

    # Recessed downlights along perimeter soffit
    dl_xs = [soffit / 2.0, width - soffit / 2.0]
    dl_ys = [depth * 0.22, depth * 0.50, depth * 0.78]
    for dx in dl_xs:
        for dy in dl_ys:
            msp.add_blockref("SYM_DOWNLIGHT", (dx, dy), dxfattribs={"layer": "E-LITE"})

    # Linear LED cove wash along West TV wall
    msp.add_line((soffit + 40, soffit + 150), (soffit + 40, depth - soffit - 150), dxfattribs={"layer": "E-LITE"})
    add_text(msp, "LED COVE 3000K", (soffit + 100, depth * 0.32), height=65, layer="E-LITE", rotation=90)

    add_dim_chain_h(msp, depth + 200, [0, soffit, cx, width - soffit, width], offset=320)
    add_dim_chain_v(msp, -200, [0, dl_ys[0], dl_ys[1], dl_ys[2], depth], offset=-360)

    add_title_block(
        msp,
        "CAD-03",
        "LIVING ROOM REFLECTED CEILING PLAN (RCP)",
        f"SOFFIT H={int(height - 150)} mm | MAIN H={int(height)} mm",
        -200,
        -880,
        width + 400,
    )
    return doc


def build_elevations(width: float, depth: float, height: float) -> ezdxf.document.Drawing:
    """Build Drawing 4: Interior Wall Elevations (West TV Wall & East Sofa Wall)."""
    doc = setup_document()
    msp = doc.modelspace()

    gap = 900.0
    # Elevation A: West TV Wall (span = depth)
    draw_rect(msp, 0, 0, depth, height, "A-WALL")
    msp.add_line((-250, 0), (depth + 250, 0), dxfattribs={"layer": "A-ANNO-DIMS"})
    add_text(msp, "FFL ±0.000", (-240, 40), height=65, layer="A-ANNO-DIMS")

    # TV Console + mounted TV screen
    tv_len = min(2400.0, depth * 0.48)
    tv_x1 = (depth - tv_len) / 2.0
    draw_rect(msp, tv_x1, 180, tv_len, 420, "A-FURN")
    draw_rect(msp, depth / 2.0 - 750, 820, 1500, 860, "A-FURN")
    add_text(msp, "65\" TV", (depth / 2.0 - 180, 1220), height=80, layer="A-FURN")

    # Dropped ceiling soffit band
    soffit_h = 150.0
    msp.add_line((0, height - soffit_h), (depth, height - soffit_h), dxfattribs={"layer": "A-CEIL"})

    # Outlets on TV wall elevation
    msp.add_blockref("SYM_POWR_OUTLET", (depth / 2.0 - 450, 350), dxfattribs={"layer": "E-POWR"})
    msp.add_blockref("SYM_DATA_RJ45", (depth / 2.0, 350), dxfattribs={"layer": "E-DATA"})
    msp.add_blockref("SYM_POWR_OUTLET", (depth / 2.0 + 450, 350), dxfattribs={"layer": "E-POWR"})

    add_dim_chain_h(msp, height, [0, tv_x1, tv_x1 + tv_len, depth], offset=280)
    add_dim_chain_v(msp, depth, [0, 350, 600, height - soffit_h, height], offset=320)
    add_text(msp, "ELEVATION A — WEST TV WALL", (0, -240), height=95, layer="A-ANNO-TEXT")

    # Elevation B: East Sofa Wall (placed to the right of Elevation A)
    bx = depth + gap
    draw_rect(msp, bx, 0, depth, height, "A-WALL")
    msp.add_line((bx - 200, 0), (bx + depth + 200, 0), dxfattribs={"layer": "A-ANNO-DIMS"})
    sofa_len = min(2600.0, depth * 0.52)
    sx1 = bx + (depth - sofa_len) / 2.0
    draw_rect(msp, sx1, 0, sofa_len, 780, "A-FURN")
    draw_rect(msp, bx + depth / 2.0 - 700, 1250, 1400, 950, "A-FURN")
    add_text(msp, "ARTWORK", (bx + depth / 2.0 - 240, 1680), height=80, layer="A-FURN")
    msp.add_line((bx, height - soffit_h), (bx + depth, height - soffit_h), dxfattribs={"layer": "A-CEIL"})
    msp.add_blockref("SYM_POWR_OUTLET", (sx1 - 180, 350), dxfattribs={"layer": "E-POWR"})
    msp.add_blockref("SYM_POWR_OUTLET", (sx1 + sofa_len + 180, 350), dxfattribs={"layer": "E-POWR"})

    add_dim_chain_h(msp, height, [bx, sx1, sx1 + sofa_len, bx + depth], offset=280)
    add_dim_chain_v(msp, bx + depth, [0, 350, 780, height - soffit_h, height], offset=320)
    add_text(msp, "ELEVATION B — EAST SOFA WALL", (bx, -240), height=95, layer="A-ANNO-TEXT")

    add_title_block(
        msp,
        "CAD-04",
        "LIVING ROOM INTERIOR ELEVATIONS (WEST & EAST)",
        f"WALL SPAN: {int(depth)} mm | CEILING H={int(height)} mm",
        0,
        -760,
        depth * 2 + gap,
    )
    return doc


def render_png(doc: ezdxf.document.Drawing, png_path: Path, dpi: int = 200) -> None:
    """Render DXF modelspace to a high-DPI PNG preview using matplotlib."""
    fig = plt.figure(figsize=(12, 9), dpi=dpi)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ctx = RenderContext(doc)
    out = MatplotlibBackend(ax)
    Frontend(ctx, out).draw_layout(doc.modelspace(), finalize=True)
    ax.set_aspect("equal", adjustable="datalim")
    fig.savefig(png_path, dpi=dpi)
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate 4 R2018 DXF construction drawings + PNG previews."
    )
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    parser.add_argument("--width", type=float, default=4150.0, help="Room width in mm")
    parser.add_argument("--depth", type=float, default=5000.0, help="Room depth in mm")
    parser.add_argument("--height", type=float, default=2800.0, help="Ceiling height in mm")
    parser.add_argument("--dpi", type=int, default=200, help="PNG preview DPI")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    builders = [
        ("living_room_mep", build_mep_plan),
        ("living_room_tiling", build_tiling_plan),
        ("living_room_ceiling", build_ceiling_plan),
        ("living_room_elevations", build_elevations),
    ]

    total_errors = 0
    for stem, builder in builders:
        doc = builder(args.width, args.depth, args.height)
        auditor = doc.audit()
        err_count = len(auditor.errors)
        fix_count = len(auditor.fixes)
        total_errors += err_count

        dxf_path = args.out_dir / f"{stem}.dxf"
        png_path = args.out_dir / f"{stem}.png"
        doc.saveas(dxf_path)
        render_png(doc, png_path, dpi=args.dpi)

        print(
            f"[CAD] {dxf_path.name}: audit_errors={err_count}, audit_fixes={fix_count}, "
            f"png={png_path.name}"
        )
        if err_count:
            for err in auditor.errors:
                print(f"  ERROR: {err}", file=sys.stderr)

    return 1 if total_errors > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
