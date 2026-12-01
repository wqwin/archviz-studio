---
name: archviz-bom-clearance
description: >-
  Automated spatial clearance audit and contractor-ready BoM/QTO generator for
  Blender ArchViz scenes. Checks hero furniture ergonomics, ceiling height, and
  circulation gaps, and exports CSV + Markdown procurement schedules with
  1688/Taobao/JD/PolyHaven sourcing columns.
---

# ArchViz BoM & Spatial Clearance Auto-Check / 空间净距质检与工程量清单

Automatically audit 3D Blender interior scenes for real-world ergonomic clearances and extract contractor-ready Bill of Materials (BoM) / Quantity Take-Off (QTO) schedules with procurement links for **1688**, **Taobao (淘宝)**, **JD (京东)**, and **PolyHaven**.

在交付渲染图或施工图前，自动对 Blender 场景进行**人体工学净距质检**（沙发-茶几、休闲椅-边几/茶几、电视柜-动线通道、层高/吊顶净高），并一键导出带 **1688 / 淘宝 / 京东 / PolyHaven** 采购寻源列的施工级 BoM/QTO 清单。

---

## 1. Quick Start / 快速运行

Run headless Blender with `--factory-startup` and pass script arguments after `--`:

```powershell
"D:\Tools\Blender\blender-5.2.4-windows-x64\blender.exe" --background --factory-startup `
  --python "D:\Dev\antigravity-scratch\archviz-studio-repo\scripts\bom_and_clearance.py" -- `
  --blend "path\to\scene.blend" `
  --out-dir "path\to\output_dir" `
  --floor-area 20.75
```

### Arguments / 参数说明
- `--blend <path>`: Path to the `.blend` file to inspect (optional if `.blend` is passed before `--python`).
- `--out-dir <dir>`: Output directory for generated reports (created automatically if missing).
- `--floor-area <float>`: Optional room floor area in $\text{m}^2$. If omitted, the script estimates footprint from floor/rug/ceiling geometry.

---

## 2. Spatial Clearance Rules / 空间净距质检标准

Aligned with `archviz-design-guardrails`:

| Check Pair / 检测项 | Pass Threshold / 合格标准 | Rationale / 人体工学与施工依据 |
| :--- | :--- | :--- |
| **Sofa ↔ Coffee Table** (`sofa-coffee_table`) | **0.30 m – 0.65 m** (ideal 0.35–0.50 m) | $< 0.30\text{ m}$ blocks legroom; $> 0.65\text{ m}$ makes reaching drinks uncomfortable. |
| **Lounge Chair ↔ Table** (`lounge_chair-table`) | **≥ 0.30 m** (ideal 0.35–0.60 m) | Ensures comfortable seated swivel/egress without knee collision. |
| **Console ↔ Circulation** (`console-circulation`) | **≥ 0.75 m** (warn 0.60–0.75 m, fail $< 0.60\text{ m}$) | Primary living room walkway between TV console/wall and coffee table/seating. |
| **Ceiling Height** (`ceiling_height`) | **≥ 2.40 m** (note if $< 2.60\text{ m}$) | Verifies dropped ceiling/downlight height above floor; flags low headroom for decorative bulkheads. |

---

## 3. Generated Outputs / 输出文件

1. **`clearance_report.json`** — Machine-readable spatial audit:
   - `detected_hero_objects`: World-space bounding boxes (`min`, `max`, `dimensions_m`) in meters.
   - `clearance_checks`: Gap distances (`gap_m`, `gap_cm`), thresholds, `status` (`PASS` / `WARN` / `FAIL`), and rationale.
   - `summary`: Overall pass/warn/fail counts.
2. **`bom_schedule.csv`** — UTF-8 BOM (`utf-8-sig`) spreadsheet ready for Excel/WPS with procurement columns:
   - `Category`, `Item_Name`, `Material`, `Qty`, `Unit`, `Dimensions_m`, `Area_m2`
   - `Est_Unit_Price_CNY`, `Est_Total_CNY`
   - `Procurement_Source` (`1688` / `Taobao` / `JD` / `PolyHaven` / `Custom Millwork`)
   - `Search_Keywords_ZH_EN`, `Notes`
3. **`bom_report.md`** — Human-readable Markdown report combining the Spatial Clearance Audit table, Category Cost Rollup, and Contractor BoM/Procurement table.

---

## 4. Procurement Channel Guide / 采购寻源映射规范

| Source / 渠道 | Best Used For / 适用物料 |
| :--- | :--- |
| **1688** | Bulk hard finishes (microcement, travertine slabs, oak veneer panels, recessed anti-glare downlights, sheer blinds). |
| **Taobao (淘宝)** | Designer hero furniture & soft furnishings (bouclé sofas, lounge chairs, marble coffee tables, ceramic vases, art books, throw pillows). |
| **JD (京东)** | Standardized MEP, smart lighting drivers, appliances, and fast-delivery hardware. |
| **PolyHaven** | Free CC0 3D assets & PBR textures used in visualization (reference only; replace with physical SKUs for site procurement). |
| **Custom Millwork (全屋定制)** | Site-measured TV feature walls, integrated consoles, and built-in cabinetry. |
