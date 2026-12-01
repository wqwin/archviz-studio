---
name: archviz-cad-drawings
description: >-
  Generate R2018 DXF vector construction drawings and matching PNG previews
  using ezdxf and matplotlib with standardized AIA/archviz CAD layers, reusable
  MEP/lighting blocks, text styles, continuous dimension chains, and automated
  doc.audit() validation.
---

# ArchViz Vector CAD + PNG Construction Drawings

Use this skill whenever generating construction-grade 2D CAD deliverables (`.dxf` + `.png` dual output) from room dimensions or interior layouts. All drawings target **AutoCAD R2018 (`AC1032`)** in **millimeters (mm)** with zero-error `doc.audit()` validation.

## Standard CAD Layer Convention

Every generated DXF uses consistent layer naming, ACI colors, and linetypes:

| Layer | Purpose | ACI Color |
| :--- | :--- | :--- |
| `A-WALL` | Structural & partition walls (double-line wall thickness, openings) | `7` (White/Black) |
| `A-FURN` | Loose & built-in furniture footprints, cabinetry, elevation profiles | `8` (Dark Gray) |
| `E-LITE` | Lighting fixtures (downlights, linear coves, pendants, switches) | `2` (Yellow) |
| `E-POWR` | Power outlets, appliance circuits, floor sockets | `1` (Red) |
| `E-DATA` | Low-voltage data/network (RJ45, TV/HDMI conduits, router/AP) | `4` (Cyan) |
| `P-SANR` | Plumbing / sanitary / HVAC condensate & drain points | `5` (Blue) |
| `A-CEIL` | Reflected ceiling soffits, curtain pelmets, shadow-gap coves | `6` (Magenta) |
| `A-ANNO-DIMS` | Continuous dimension chains, elevation markers, grid callouts | `3` (Green) |

Helper layers (`A-FLOR-PATT` for tile grids, `A-ANNO-TEXT` for labels/schedules, `A-ANNO-TTLB` for title blocks) may be included for readability.

## Standard 4-Drawing Deliverable Set

Running `scripts/generate_cad_drawings.py` produces four paired DXF + PNG files:

1. **`living_room_mep.dxf` / `.png`** — Plan view with walls, furniture clearances, `E-POWR` / `E-DATA` / `E-LITE` / `P-SANR` block symbols, mounting heights, and continuous perimeter dimension chains.
2. **`living_room_tiling.dxf` / `.png`** — Floor finish plan with modular tile grid (`A-FLOR-PATT`), start-point datum block, cut-tile margin callouts, and dimension chains.
3. **`living_room_ceiling.dxf` / `.png`** — Reflected Ceiling Plan (RCP) with `A-CEIL` dropped soffits, curtain pocket, `E-LITE` fixture blocks, and lighting circuit/spacing dimensions.
4. **`living_room_elevations.dxf` / `.png`** — Interior wall elevations (TV/media wall and opposite/adjacent walls) with FFL `±0.000` datum, ceiling height, outlet/panel elevations, and vertical/horizontal dimension chains.

## Quick Execution

```powershell
uv run --with ezdxf --with matplotlib python scripts/generate_cad_drawings.py `
  --out-dir ./cad_output `
  --width 4150 `
  --depth 5000 `
  --height 2800
```

### Verification Checklist
- Every DXF opens cleanly in AutoCAD / LibreCAD / QCAD (`R2018`, units `mm`).
- Every DXF passes `doc.audit()` with `0` errors.
- Every DXF has a matching high-DPI `.png` preview rendered via `ezdxf.addons.drawing` + `matplotlib` for immediate visual QA.
- Dimension chains are continuous (`add_linear_dim(...).render()`) with legible text height scaled to room size.
