"""Headless Blender script for ArchViz spatial clearance auto-check and BoM/QTO export.

Usage:
    blender --background --factory-startup --python bom_and_clearance.py -- \
        --blend <path.blend> --out-dir <output_dir> [--floor-area 20.75]
"""

import argparse
import csv
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import mathutils


# ---------------------------------------------------------------------------
# CLI Parsing
# ---------------------------------------------------------------------------

def parse_args(argv):
    """Parse arguments passed after '--' in Blender CLI."""
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(
        description="Run spatial clearance checks and export BoM/QTO from a Blender scene."
    )
    parser.add_argument("--blend", type=str, default=None, help="Path to .blend file")
    parser.add_argument("--out-dir", type=str, required=True, help="Output directory")
    parser.add_argument(
        "--floor-area",
        type=float,
        default=None,
        help="Optional room floor area in m^2 (auto-estimated if omitted)",
    )
    return parser.parse_args(argv)


# ---------------------------------------------------------------------------
# Geometry & Bounding Box Helpers
# ---------------------------------------------------------------------------

def get_unit_scale():
    """Return multiplier to convert Blender units to meters."""
    us = bpy.context.scene.unit_settings
    if us.system == "IMPERIAL":
        return 0.3048 * (us.scale_length or 1.0)
    return us.scale_length or 1.0


def world_bbox(obj, scale=1.0):
    """Return (min_vec, max_vec) in meters for a Blender object's world AABB."""
    mw = obj.matrix_world
    corners = [mw @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x * scale for c in corners]
    ys = [c.y * scale for c in corners]
    zs = [c.z * scale for c in corners]
    return (
        [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
        [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
    )


def bbox_dims(bmin, bmax):
    """Return [dx, dy, dz] rounded to 3 decimals."""
    return [round(bmax[i] - bmin[i], 3) for i in range(3)]


def xy_aabb_gap(a_min, a_max, b_min, b_max):
    """Minimum Euclidean gap in XY plane between two AABBs (0.0 if overlapping)."""
    dx = max(0.0, a_min[0] - b_max[0], b_min[0] - a_max[0])
    dy = max(0.0, a_min[1] - b_max[1], b_min[1] - a_max[1])
    return math.hypot(dx, dy)


def merge_bboxes(boxes):
    """Merge a list of (bmin, bmax) tuples into one enclosing AABB."""
    bmin = [min(b[0][i] for b in boxes) for i in range(3)]
    bmax = [max(b[1][i] for b in boxes) for i in range(3)]
    return bmin, bmax


def material_sub_bboxes(obj, scale=1.0, keywords=None):
    """Extract world AABBs per material slot inside a merged mesh object."""
    if obj.type != "MESH" or not obj.data.polygons:
        return {}
    mw = obj.matrix_world
    verts = obj.data.vertices
    slots = {
        i: (m.name if m else f"Slot_{i}")
        for i, m in enumerate(obj.data.materials)
    }
    extrema = {}  # slot_idx -> [min_x, min_y, min_z, max_x, max_y, max_z]
    for poly in obj.data.polygons:
        idx = poly.material_index
        mat_name = slots.get(idx, f"Slot_{idx}")
        if keywords and not any(k in mat_name.lower() for k in keywords):
            continue
        for vi in poly.vertices:
            co = mw @ verts[vi].co
            x, y, z = co.x * scale, co.y * scale, co.z * scale
            if idx not in extrema:
                extrema[idx] = [x, y, z, x, y, z]
            else:
                e = extrema[idx]
                if x < e[0]: e[0] = x
                if y < e[1]: e[1] = y
                if z < e[2]: e[2] = z
                if x > e[3]: e[3] = x
                if y > e[4]: e[4] = y
                if z > e[5]: e[5] = z

    results = {}
    for idx, e in extrema.items():
        name = slots.get(idx, f"Slot_{idx}")
        results[f"{obj.name}::{name}[{idx}]"] = (
            [round(e[0], 4), round(e[1], 4), round(e[2], 4)],
            [round(e[3], 4), round(e[4], 4), round(e[5], 4)],
        )
    return results


def compute_object_surface_area_by_material(obj, scale=1.0):
    """Compute world-space surface area (m^2) per material name for a mesh object."""
    areas = defaultdict(float)
    if obj.type != "MESH" or not obj.data.polygons:
        return areas

    # Account for object scale in world space using average area factor
    sx, sy, sz = obj.matrix_world.to_scale()
    # Exact per-polygon world area if non-uniform scale, else fast scalar
    uniform = abs(sx - sy) < 1e-4 and abs(sy - sz) < 1e-4
    mats = obj.data.materials
    if uniform:
        factor = (abs(sx) * scale) ** 2
        for poly in obj.data.polygons:
            m = mats[poly.material_index] if poly.material_index < len(mats) else None
            mname = m.name if m else "Unassigned"
            areas[mname] += poly.area * factor
    else:
        mw3 = obj.matrix_world.to_3x3() * scale
        verts = obj.data.vertices
        for poly in obj.data.polygons:
            m = mats[poly.material_index] if poly.material_index < len(mats) else None
            mname = m.name if m else "Unassigned"
            if len(poly.vertices) >= 3:
                v0 = mw3 @ verts[poly.vertices[0]].co
                area = 0.0
                for k in range(1, len(poly.vertices) - 1):
                    v1 = mw3 @ verts[poly.vertices[k]].co
                    v2 = mw3 @ verts[poly.vertices[k + 1]].co
                    area += 0.5 * (v1 - v0).cross(v2 - v0).length
                areas[mname] += area
    return areas


# ---------------------------------------------------------------------------
# Hero Furniture Detection & Clearance Audit
# ---------------------------------------------------------------------------

def detect_hero_objects(scale=1.0):
    """Detect hero furniture & architectural references in the scene."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    heroes = {}

    def find_first_bbox(patterns, exclude=()):
        matches = []
        for o in meshes:
            nl = o.name.lower()
            if any(ex in nl for ex in exclude):
                continue
            if any(re.search(pat, nl) for pat in patterns):
                matches.append((o.name, world_bbox(o, scale)))
        if not matches:
            return None
        if len(matches) == 1:
            return {"source": matches[0][0], "min": matches[0][1][0], "max": matches[0][1][1]}
        bmin, bmax = merge_bboxes([m[1] for m in matches])
        return {
            "source": f"{matches[0][0]} (+{len(matches)-1} parts)",
            "min": bmin,
            "max": bmax,
        }

    # 1. Coffee table
    ct = find_first_bbox([r"coffee_?table", r"coffeetable", r"tea_?table"])
    if ct:
        heroes["coffee_table"] = ct

    # 2. Lounge chair
    lc = find_first_bbox([r"lounge_?chair", r"armchair", r"accent_?chair"])
    if lc:
        heroes["lounge_chair"] = lc

    # 3. Side table
    st = find_first_bbox([r"side_?table", r"end_?table"])
    if st:
        heroes["side_table"] = st

    # 4. TV Console / Lower credenza
    tv_con = find_first_bbox([r"console", r"tv_?cabinet", r"credenza", r"tvwall_travertine_lower"])
    if tv_con:
        heroes["console"] = tv_con

    # 5. Sofa (standalone object OR inferred from throw_pillows + sofa material in base mesh)
    sofa = find_first_bbox([r"\bsofa\b", r"couch", r"sectional"])
    if not sofa:
        # Check merged architecture base for sofa-related material slots near throw pillows
        pillow_objs = [o for o in meshes if "pillow" in o.name.lower()]
        arch_objs = [o for o in meshes if "architecture" in o.name.lower() or len(o.data.materials) > 20]
        if arch_objs:
            sub = material_sub_bboxes(
                arch_objs[0],
                scale,
                keywords=("sofa", "boucle", "smokedwalnut", "couch"),
            )
            # Filter sub-boxes that are furniture-sized (dz < 1.2m) and near pillows if pillows exist
            candidates = []
            if pillow_objs:
                pmin, pmax = merge_bboxes([world_bbox(p, scale) for p in pillow_objs])
                for k, (smin, smax) in sub.items():
                    dz = smax[2] - smin[2]
                    if dz <= 1.2 and xy_aabb_gap(smin, smax, pmin, pmax) < 0.8:
                        candidates.append((k, (smin, smax)))
            if candidates:
                bmin, bmax = merge_bboxes([c[1] for c in candidates])
                sofa = {
                    "source": f"inferred:{candidates[0][0]}",
                    "min": bmin,
                    "max": bmax,
                }
            elif pillow_objs:
                pmin, pmax = merge_bboxes([world_bbox(p, scale) for p in pillow_objs])
                sofa = {
                    "source": "inferred:throw_pillows_cluster",
                    "min": pmin,
                    "max": pmax,
                }
    if sofa:
        heroes["sofa"] = sofa

    # 6. Ceiling / Dropped ceiling height reference
    ceiling_fixtures = [
        o for o in meshes
        if any(k in o.name.lower() for k in ("fixture_", "downlight", "spotcup", "ceiling"))
        and "roof" not in o.name.lower()
    ]
    roof_objs = [o for o in meshes if "roof_ceiling" in o.name.lower() or "roof" in o.name.lower()]
    if ceiling_fixtures:
        fboxes = [world_bbox(o, scale) for o in ceiling_fixtures]
        # Use median/min Z of interior fixtures as clear dropped ceiling height
        zs = sorted(b[0][2] for b in fboxes if b[0][2] > 1.8)
        if zs:
            heroes["ceiling_dropped_z"] = round(zs[0], 3)
    if roof_objs:
        rboxes = [world_bbox(o, scale) for o in roof_objs]
        rzs = [b[0][2] for b in rboxes if b[0][2] > 2.0]
        if rzs:
            heroes["ceiling_structural_z"] = round(min(rzs), 3)

    for k, v in list(heroes.items()):
        if isinstance(v, dict) and "min" in v:
            v["dimensions_m"] = bbox_dims(v["min"], v["max"])

    return heroes


def run_clearance_checks(heroes):
    """Evaluate spatial clearance rules and return structured check results."""
    checks = []

    def add_check(name, pair, gap_m, target_desc, status, rationale):
        checks.append({
            "check": name,
            "pair": pair,
            "gap_m": round(gap_m, 3) if gap_m is not None else None,
            "gap_cm": round(gap_m * 100, 1) if gap_m is not None else None,
            "target": target_desc,
            "status": status,
            "rationale": rationale,
        })

    # 1. Sofa <-> Coffee Table
    if "sofa" in heroes and "coffee_table" in heroes:
        g = xy_aabb_gap(
            heroes["sofa"]["min"], heroes["sofa"]["max"],
            heroes["coffee_table"]["min"], heroes["coffee_table"]["max"],
        )
        if 0.30 <= g <= 0.65:
            status = "PASS"
            rat = "Comfortable legroom and reach (target 30-65 cm)."
        elif g < 0.30:
            status = "FAIL" if g < 0.20 else "WARN"
            rat = f"Too tight ({g*100:.1f} cm < 30 cm); restricts knee clearance and passage."
        else:
            status = "WARN"
            rat = f"Slightly far ({g*100:.1f} cm > 65 cm); requires leaning forward to reach table."
        add_check("sofa-coffee_table", "Sofa <-> Coffee Table", g, "0.30 - 0.65 m", status, rat)
    else:
        add_check(
            "sofa-coffee_table", "Sofa <-> Coffee Table", None, "0.30 - 0.65 m",
            "SKIP", "Could not detect both sofa and coffee_table in scene."
        )

    # 2. Lounge Chair <-> Coffee Table
    if "lounge_chair" in heroes and "coffee_table" in heroes:
        g = xy_aabb_gap(
            heroes["lounge_chair"]["min"], heroes["lounge_chair"]["max"],
            heroes["coffee_table"]["min"], heroes["coffee_table"]["max"],
        )
        if g >= 0.30:
            status = "PASS"
            rat = "Adequate seated legroom and egress clearance (>= 30 cm)."
        else:
            status = "FAIL" if g < 0.20 else "WARN"
            rat = f"Tight chair-to-table gap ({g*100:.1f} cm < 30 cm)."
        add_check("lounge_chair-table", "Lounge Chair <-> Coffee Table", g, ">= 0.30 m", status, rat)
    else:
        add_check(
            "lounge_chair-table", "Lounge Chair <-> Coffee Table", None, ">= 0.30 m",
            "SKIP", "Could not detect both lounge_chair and coffee_table in scene."
        )

    # 3. Console <-> Circulation (TV Console to Coffee Table walkway)
    if "console" in heroes and "coffee_table" in heroes:
        g = xy_aabb_gap(
            heroes["console"]["min"], heroes["console"]["max"],
            heroes["coffee_table"]["min"], heroes["coffee_table"]["max"],
        )
        if g >= 0.75:
            status = "PASS"
            rat = "Primary living room walkway meets >= 75 cm ergonomic standard."
        elif g >= 0.60:
            status = "WARN"
            rat = f"Walkway is narrow ({g*100:.1f} cm); 75-90 cm recommended for comfortable passage."
        else:
            status = "FAIL"
            rat = f"Walkway obstructed ({g*100:.1f} cm < 60 cm minimum)."
        add_check("console-circulation", "TV Console <-> Coffee Table Walkway", g, ">= 0.75 m", status, rat)
    else:
        add_check(
            "console-circulation", "TV Console <-> Coffee Table Walkway", None, ">= 0.75 m",
            "SKIP", "Could not detect both console and coffee_table in scene."
        )

    # 4. Ceiling Height
    ceil_h = heroes.get("ceiling_dropped_z") or heroes.get("ceiling_structural_z")
    if ceil_h is not None:
        if ceil_h >= 2.60:
            status = "PASS"
            rat = "Generous clear ceiling height (>= 2.60 m)."
        elif ceil_h >= 2.40:
            status = "PASS"
            rat = (
                f"Clear height {ceil_h:.2f} m meets 2.40 m minimum, but < 2.60 m: "
                "avoid deep decorative dropped ceilings (per archviz-design-guardrails)."
            )
        else:
            status = "FAIL"
            rat = f"Low ceiling height ({ceil_h:.2f} m < 2.40 m); risk of claustrophobic headroom."
        add_check("ceiling_height", "Floor <-> Clear Ceiling", ceil_h, ">= 2.40 m (2.60 m ideal)", status, rat)
    else:
        add_check("ceiling_height", "Floor <-> Clear Ceiling", None, ">= 2.40 m", "SKIP", "No ceiling reference found.")

    return checks


# ---------------------------------------------------------------------------
# BoM / QTO Classification & Procurement Mapping
# ---------------------------------------------------------------------------

def normalize_item_group(name):
    """Group repetitive numbered mesh names into clean BoM line items."""
    n = re.sub(r"\.\d{3}$", "", name)
    if n.startswith("ArtBook_"):
        return "ArtBook_Collection_Set"
    if n.startswith("Fixture_SofaWall_DeepCup"):
        return "Fixture_SofaWall_DeepCup"
    if n.startswith("Fixture_TVWall_DeepCup"):
        return "Fixture_TVWall_DeepCup"
    if n.startswith("TVWall_OakPanel_"):
        return "TVWall_OakPanel"
    if n.startswith("Blind_Cord_"):
        return "Blind_Cord_Assembly"
    if n.startswith("throw_pillows_"):
        return "Throw_Pillow_Set"
    if n.startswith("potted_plant_01_"):
        return "Potted_Plant_01_Ficus"
    if n.startswith("potted_plant_02_"):
        return "Potted_Plant_02_Accent"
    if n.startswith("magazine_01_"):
        return "Magazine_Decor_Set"
    return n


def classify_and_price(group_name, mat_name, area_m2):
    """Return (category, unit, unit_price_cny, source, keywords, notes)."""
    gl = group_name.lower()
    ml = mat_name.lower()

    if "tree_small" in gl:
        return ("Greenery & Exterior", "set", 0.0, "PolyHaven", "PolyHaven tree_small_02 (CC0)", "Exterior backdrop foliage")
    if "potted_plant" in gl:
        return ("Greenery & Exterior", "set", 680.0, "Taobao", "仿真/真植琴叶榕 陶土花盆 / Indoor potted plant", "Living room corner greenery")
    if "fixture_" in gl or "spotcup" in gl or "downlight" in gl:
        return ("Lighting & MEP", "pcs", 168.0, "JD", "深杯防眩射灯 5000K/4000K / Deep-baffle anti-glare spotlight", "Ra>=95 anti-glare recessed trim")
    if "blind_" in gl:
        return ("Soft Furnishings & Decor", "set", 1850.0, "1688", "梦幻帘/香格里拉柔纱帘 / Sheer Shangri-La window blind", "Custom window width")
    if "coffeetable" in gl or "coffee_table" in gl or "calacatta" in ml:
        return ("Hero Furniture", "pcs", 4200.0, "Taobao", "宝格丽紫奢石茶几 / Calacatta Viola marble coffee table", "Natural/sintered stone top")
    if "lounge_chair" in gl:
        return ("Hero Furniture", "pcs", 3600.0, "Taobao", "中古风单人休闲椅 / Mid-century lounge chair", "Verify 30+ cm clearance to table")
    if "side_table" in gl:
        return ("Hero Furniture", "pcs", 980.0, "Taobao", "极简实木/石材边几 / Minimalist side table", "Sofa end accent table")
    if "tvwall_travertine" in gl:
        return ("Architecture / Wall & Ceiling", "m2", 520.0, "1688", "奶油多孔洞石岩板 / Cream travertine slab", "Custom Millwork + stone cladding")
    if "tvwall_oakpanel" in gl or "tvwall_darkbacking" in gl:
        return ("Architecture / Wall & Ceiling", "m2", 380.0, "Custom Millwork", "烟熏橡木饰面板 / Warm oak veneer panel", "Shadow-groove backing")
    if "throw_pillow" in gl:
        return ("Soft Furnishings & Decor", "pcs", 145.0, "Taobao", "亚麻/灯芯绒抱枕 / Linen & corduroy throw pillow", "Color-matched soft accents")
    if "ceramic_vase" in gl or "wooden_bowl" in gl or "bowl_" in gl:
        return ("Soft Furnishings & Decor", "pcs", 220.0, "PolyHaven / Taobao", "侘寂风粗陶花瓶/胡桃木果盘 / Speckled stoneware vase", "Tabletop styling prop")
    if "artbook" in gl or "magazine" in gl:
        return ("Soft Furnishings & Decor", "set", 180.0, "Taobao", "精装艺术画册摆件 / Hardcover coffee table art books", "Styling prop")
    if "architecture_base" in gl:
        if "microcement" in ml or "plaster" in ml:
            return ("Architecture / Wall & Ceiling", "m2", 260.0, "1688", "侘寂微水泥艺术漆 / Wabi-sabi microcement plaster", "Walls & ceiling finish")
        if "boucle" in ml:
            return ("Hero Furniture", "set", 8800.0, "Taobao", "羊羔绒直排/模块化沙发 / Boucle fabric sofa", "Extracted from base mesh")
        if "rug" in ml:
            return ("Flooring & Rug", "m2", 320.0, "Taobao", "极简素色羊毛地毯 / Minimalist woven area rug", "Living zone anchor")
        if "tile" in ml or "wood" in ml:
            return ("Flooring & Rug", "m2", 290.0, "1688", "柔光砖/实木复合地板 / Matte tile & smoked walnut flooring", "Low-glare finish")
        return ("Architecture / Wall & Ceiling", "m2", 180.0, "1688", f"基础硬装 ({mat_name})", "Merged architecture shell")
    if "roof_" in gl or "balcony_" in gl:
        return ("Architecture / Wall & Ceiling", "m2", 150.0, "1688", "现浇楼板/防水封顶 / Structural slab", "Envelope geometry")

    return ("Soft Furnishings & Decor", "pcs", 150.0, "Taobao", f"{group_name} ({mat_name})", "General scene item")


def extract_bom(scale=1.0):
    """Extract grouped BoM rows from all MESH objects in the scene."""
    grouped = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        group_name = normalize_item_group(obj.name)
        bmin, bmax = world_bbox(obj, scale)
        dims = bbox_dims(bmin, bmax)
        mat_areas = compute_object_surface_area_by_material(obj, scale)
        if not mat_areas:
            mat_areas = {"Unassigned": 0.0}

        # For huge merged architecture shells, keep top 12 materials by area to stay concise
        if len(mat_areas) > 12:
            sorted_mats = sorted(mat_areas.items(), key=lambda x: x[1], reverse=True)[:12]
        else:
            sorted_mats = list(mat_areas.items())

        for mat_name, area in sorted_mats:
            key = (group_name, mat_name)
            if key not in grouped:
                grouped[key] = {
                    "objects": set(),
                    "area_m2": 0.0,
                    "dims": dims,
                }
            grouped[key]["objects"].add(obj.name)
            grouped[key]["area_m2"] += area

    rows = []
    for (group_name, mat_name), info in sorted(grouped.items()):
        area_m2 = round(info["area_m2"], 2)
        obj_count = len(info["objects"])
        cat, unit, unit_price, source, kw, notes = classify_and_price(group_name, mat_name, area_m2)
        qty = area_m2 if unit == "m2" else obj_count
        total_cny = round(qty * unit_price, 2)
        d = info["dims"]
        rows.append({
            "Category": cat,
            "Item_Name": group_name,
            "Material": mat_name,
            "Qty": round(qty, 2) if unit == "m2" else int(qty),
            "Unit": unit,
            "Dimensions_m": f"{d[0]:.2f}x{d[1]:.2f}x{d[2]:.2f}",
            "Area_m2": area_m2,
            "Est_Unit_Price_CNY": unit_price,
            "Est_Total_CNY": total_cny,
            "Procurement_Source": source,
            "Search_Keywords_ZH_EN": kw,
            "Notes": notes,
        })
    return rows


# ---------------------------------------------------------------------------
# Report Writers
# ---------------------------------------------------------------------------

def write_outputs(out_dir, blend_path, floor_area, heroes, checks, bom_rows):
    """Write clearance_report.json, bom_schedule.csv, and bom_report.md."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # Summary counts
    passed = sum(1 for c in checks if c["status"] == "PASS")
    warns = sum(1 for c in checks if c["status"] == "WARN")
    failed = sum(1 for c in checks if c["status"] == "FAIL")
    skipped = sum(1 for c in checks if c["status"] == "SKIP")
    overall = "FAIL" if failed > 0 else ("WARN" if warns > 0 else "PASS")

    clearance_data = {
        "blend_file": str(blend_path),
        "unit_system": bpy.context.scene.unit_settings.system,
        "floor_area_m2": floor_area,
        "detected_hero_objects": heroes,
        "clearance_checks": checks,
        "summary": {
            "total_checks": len(checks),
            "passed": passed,
            "warnings": warns,
            "failed": failed,
            "skipped": skipped,
            "overall_status": overall,
        },
    }

    json_file = out_path / "clearance_report.json"
    json_file.write_text(json.dumps(clearance_data, indent=2, ensure_ascii=False), encoding="utf-8")

    # CSV (UTF-8 with BOM for Excel compatibility)
    csv_file = out_path / "bom_schedule.csv"
    fieldnames = [
        "Category", "Item_Name", "Material", "Qty", "Unit",
        "Dimensions_m", "Area_m2", "Est_Unit_Price_CNY", "Est_Total_CNY",
        "Procurement_Source", "Search_Keywords_ZH_EN", "Notes",
    ]
    with csv_file.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(bom_rows)

    # Markdown Report
    cat_totals = defaultdict(float)
    grand_total = 0.0
    for r in bom_rows:
        cat_totals[r["Category"]] += r["Est_Total_CNY"]
        grand_total += r["Est_Total_CNY"]

    md_lines = [
        "# ArchViz Spatial Clearance & BoM/QTO Report",
        "",
        f"- **Blend File**: `{blend_path}`",
        f"- **Floor Area**: `{floor_area:.2f} m²`",
        f"- **Clearance Overall Status**: **{overall}** ({passed} PASS / {warns} WARN / {failed} FAIL / {skipped} SKIP)",
        f"- **Estimated BoM Subtotal**: **¥{grand_total:,.2f} CNY** ({len(bom_rows)} line items)",
        "",
        "## 1. Spatial Clearance Auto-Check",
        "",
        "| Check | Pair | Gap | Target | Status | Rationale |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for c in checks:
        gap_str = f"{c['gap_m']:.3f} m ({c['gap_cm']:.1f} cm)" if c["gap_m"] is not None else "N/A"
        md_lines.append(
            f"| `{c['check']}` | {c['pair']} | {gap_str} | {c['target']} | **{c['status']}** | {c['rationale']} |"
        )

    md_lines.extend([
        "",
        "## 2. Category Cost Rollup (CNY)",
        "",
        "| Category | Estimated Subtotal (CNY) |",
        "| :--- | ---: |",
    ])
    for cat, tot in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True):
        md_lines.append(f"| {cat} | ¥{tot:,.2f} |")
    md_lines.append(f"| **Total** | **¥{grand_total:,.2f}** |")

    md_lines.extend([
        "",
        "## 3. Contractor BoM & Procurement Schedule (1688 / Taobao / JD / PolyHaven)",
        "",
        "| Category | Item | Material | Qty | Unit | Dims (m) | Area (m²) | Est. Total (CNY) | Source | Search Keywords |",
        "| :--- | :--- | :--- | ---: | :--- | :--- | ---: | ---: | :--- | :--- |",
    ])
    for r in bom_rows:
        md_lines.append(
            f"| {r['Category']} | `{r['Item_Name']}` | `{r['Material']}` | {r['Qty']} | {r['Unit']} | "
            f"{r['Dimensions_m']} | {r['Area_m2']:.2f} | ¥{r['Est_Total_CNY']:,.2f} | **{r['Procurement_Source']}** | {r['Search_Keywords_ZH_EN']} |"
        )

    md_file = out_path / "bom_report.md"
    md_file.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return json_file, csv_file, md_file, clearance_data["summary"], grand_total


def main():
    args = parse_args(sys.argv)
    if args.blend:
        bpy.ops.wm.open_mainfile(filepath=args.blend)

    blend_path = args.blend or bpy.data.filepath or "unsaved.blend"
    scale = get_unit_scale()
    heroes = detect_hero_objects(scale)
    checks = run_clearance_checks(heroes)
    bom_rows = extract_bom(scale)

    # Estimate floor area if not provided
    floor_area = args.floor_area
    if floor_area is None:
        # Try TV wall Y span * (sofa X max - TV wall X min) or default 20.75
        if "sofa" in heroes and "console" in heroes:
            w = abs(heroes["sofa"]["max"][0] - heroes["console"]["min"][0])
            d = max(
                heroes["sofa"]["max"][1] - heroes["sofa"]["min"][1],
                heroes["console"]["max"][1] - heroes["console"]["min"][1],
                4.5,
            )
            floor_area = round(w * d, 2)
        else:
            floor_area = 20.75

    json_file, csv_file, md_file, summary, grand_total = write_outputs(
        args.out_dir, blend_path, floor_area, heroes, checks, bom_rows
    )

    print("=== BOM & CLEARANCE AUTO-CHECK COMPLETE ===")
    print(f"JSON: {json_file} ({json_file.stat().st_size} bytes)")
    print(f"CSV:  {csv_file} ({csv_file.stat().st_size} bytes)")
    print(f"MD:   {md_file} ({md_file.stat().st_size} bytes)")
    print(f"Clearance Summary: {summary}")
    print(f"BoM Line Items: {len(bom_rows)} | Est. Total: CNY {grand_total:,.2f}")


if __name__ == "__main__":
    main()
