<div align="center">

<img src="assets/logo.png" alt="Archviz Studio Logo" width="140" />

# Archviz Studio

**The AI Interior & Architectural Visualization Engine for Antigravity**

*Turn CAD drawings, clay/white models (`白模`), and gray models (`灰模`) into Architectural Digest–grade 2K/4K photographs — with zero-tolerance layout lock, bundled PBR materials, and automated 1:1 native-pixel Self-QA.*

<p>
  <a href="README_ZH.md"><img src="https://img.shields.io/badge/文档-简体中文-blue?style=flat-square" alt="简体中文" /></a>
  <img src="https://img.shields.io/badge/Antigravity-Plugin%20v1.3.0-111827?style=flat-square" alt="Antigravity Plugin" />
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/Output-2K%20%2F%204K%20Ready-D97706?style=flat-square" alt="2K/4K" />
  <img src="https://img.shields.io/badge/Blender%20Library-18%20PBR%20%2B%204%20Lights-EA7600?style=flat-square" alt="Blender PBR Library" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-16A34A?style=flat-square" alt="MIT License" /></a>
</p>

[English](README.md) · [简体中文 (小白保姆级教程)](README_ZH.md)

</div>

---

## ✨ Why Archviz Studio?

Most AI rendering tools look great at a glance — **until your client zooms in and notices the lounge chair vanished, the window mullions changed, or the wood cabinet turned into plastic stripes.**

**Archviz Studio** solves this by packaging an end-to-end production pipeline into a single plug-and-play **Antigravity Plugin**:

- **Pre-Render Spatial & Furniture Inventory + Zero-Tolerance CAD Veto (`AGENTS.md`)** — Drawings and models are law. Before rendering, the agent extracts an exact inventory of walls, ceiling coves, door/window panels, and every hero furniture item (trusting written CAD dimensions over pixel ratios); after rendering, it runs a side-by-side diff + object-by-object audit where any missing or relocated item triggers an automatic **NO-SHIP** rework.
- **Standardized `--look` Lighting Presets** — Switch the entire scene mood cleanly from the same camera using 5 standardized presets (`daylight`, `bluehour`, `golden_afternoon`, `overcast_soft`, `warm_night`).
- **Automated 1:1 Native-Pixel Macro Self-QA** — High-res renders (`>= 1920px`) are automatically sliced at 100% native pixels into 4–6 macro inspection crops (fabrics, tabletop props, chair contact, wood grain, ceiling coves) and red-team scored across 9 dimensions before handoff.
- **Layout-Locked Google Flow Rendering (`gflow-cli`)** — Drives Nano Banana 2.1 `i2i` + 2K/4K upscaling via MCP & CLI directly from your own Google Flow account.
- **Bundled Znzmo 18 PBR Material & 4 Architectural Lighting Library + Blender 5.x Craft Guardrails** — 19 MB ready-to-use Blender 5.x Asset Browser library (Travertine, Calacatta Viola Marble, Burl Wood, Bouclé, Microcement, Reeded Glass, 5 ANSI IES profiles, and dappled tree Gobos), plus `AgX` vs `Khronos PBR Neutral` color management, draft-first diff iteration (`960×540 / 32 samples`), and 8 GB GPU VRAM/motion-blur playbooks.
- **Practical Interior Design & Ergonomic Guardrails (`archviz-design-guardrails`)** — Prevents "render-only" traps (glossy tiles + spotlight glare, blocked appliance clearances, desk-drawer knee collisions, kitchen vs. bathroom basin mix-ups, low-headroom ceiling bloat) and explains the real-world *why* behind every design choice.
- **Automated Spatial Clearance & Contractor BoM/QTO (`archviz-bom-clearance`, v1.3.0)** — Inspects Blender scenes to audit hero furniture circulation clearances (`>= 60 cm`) and ceiling heights, and exports contractor-ready `bom_schedule.csv` + `bom_report.md` with 1688/Taobao/JD/PolyHaven sourcing columns.
- **Vector R2018 DXF + PNG Construction Drawings (`archviz-cad-drawings`, v1.3.0)** — Compiles MEP, flooring/tiling, reflected ceiling, and wall elevation sheets into audited R2018 `.dxf` CAD files (standard `A-WALL`/`E-LITE`/`E-POWR`/`A-ANNO-DIMS` layers & continuous dimension chains) alongside PNG previews.
- **Multi-Channel Control Passes & 3DGS Walkthroughs (`export_control_passes.py`, v1.3.0)** — Exports camera-locked **Clay/AO**, **Normalized Depth**, and **LineArt** passes for strict geometry lock in `i2i`/ControlNet pipelines, plus PlanarGS / SuperSplat 3DGS client walkthrough workflows.
- **Optional Full CAD → 3D → AI Bridge** — One-click bootstrap for AutoCAD MCP, SketchUp MCP (port `9876`), and Blender MCP (port `9877`).

---

## 🖼️ Real Pipeline Showcase

> **All outputs below were generated directly by this plugin workflow — strictly preserving room geometry and furniture layout.**

| 1. Input Clay Model (`白模`) | 2. Daylight Interior (`gflow i2i`) | 3. Blue Hour 2K + 1:1 QA (`gflow upscale`) |
| :---: | :---: | :---: |
| <img src="assets/showcase/01_clay_model.jpg" alt="Clay Model Input" width="320" /> | <img src="assets/showcase/02_daylight_render.jpg" alt="Daylight Render" width="320" /> | <img src="assets/showcase/03_bluehour_2k.jpg" alt="Blue Hour 2K Render" width="320" /> |
| *Exact CAD/SketchUp geometry baseline* | *Warm limewash, Calacatta Viola marble, dappled sunlight* | *7800K twilight vs. 2800K cove glow, 100% furniture locked* |

### 🔍 Mandatory Self-QA in Action (Real Defects Caught & Fixed)

Every render must pass **Zero-Tolerance CAD/Model Fidelity** + **1:1 Native-Pixel Macro Inspection** before delivery. Two real defects intercepted and fixed autonomously by `rules/AGENTS.md`:

| 1. Zero-Tolerance Layout Veto: Missing Lounge Chair → 100% Locked Back |
| :---: |
| <img src="assets/showcase/qa_01_layout_veto_chair.jpg" alt="Zero-Tolerance Layout Veto: Missing Lounge Chair Fixed" width="880" /> |
| *An early blockout dropped the cognac leather swivel chair & sheer blinds. The Self-QA gate issued an automatic **NO-SHIP** veto and re-rendered with 100% of the approved layout locked.* |

| 2. 1:1 Native-Pixel Macro Audit: Procedural CG Stripes → Natural Wood Veneer |
| :---: |
| <img src="assets/showcase/qa_02_macro_wood_grain.jpg" alt="1:1 Macro QA: Procedural Striped Console Top Fixed to Natural Wood Veneer" width="880" /> |
| *Invisible in a small preview, a 100% native-pixel crop caught procedural zebra stripes inherited from a CG render on the TV console top (`< 8/10`). Autonomous rework replaced them with natural matte wood veneer (`9.5/10`) without moving a single object.* |

### Bundled Blender PBR Material & Lighting Library (`19 MB` included)

| 18 Procedural Architectural PBR Materials | 4 Architectural Lighting Presets + 5 IES + Tree Gobo |
| :---: | :---: |
| <img src="assets/MyBlenderLibrary/知末风_18套PBR材质库图鉴.png" alt="18 PBR Architectural Materials" width="440" /> | <img src="assets/MyBlenderLibrary/知末风_4大建筑灯光预设图鉴.png" alt="4 Architectural Lighting Presets" width="440" /> |

---

## 📦 What's Inside the Plugin

```text
archviz-studio/
├── plugin.json                        # Native Antigravity plugin manifest
├── mcp_config.json                    # Auto-mounts archviz-gflow MCP (gflow mcp run)
├── rules/
│   └── AGENTS.md                      # Always-on Mandatory Self-QA Gate (CAD veto + 1:1 crop audit)
├── skills/
│   ├── archviz-bootstrap/SKILL.md          # One-click new-machine installer & troubleshooting runbook
│   ├── archviz-gflow/SKILL.md              # Pre-Render Inventory, --look presets, i2i, 2K/4K upscale, control passes & QA
│   ├── archviz-blender-craft/SKILL.md      # Blender 5.x color/VRAM guardrails & PBR material craft
│   ├── archviz-design-guardrails/SKILL.md  # Interior ergonomics, MEP clearances & low-maintenance rationales
│   ├── archviz-bom-clearance/SKILL.md      # Spatial clearance audit & contractor BoM/QTO export (v1.3.0)
│   └── archviz-cad-drawings/SKILL.md       # Audited R2018 DXF + PNG construction drawings (v1.3.0)
├── scripts/
│   ├── setup_archviz_env.ps1          # Automated Windows dependency & library installer
│   ├── register_blender_asset_lib.py  # Headless Blender Asset Browser registration
│   ├── bom_and_clearance.py           # Blender clearance checker & BoM/QTO exporter (v1.3.0)
│   ├── generate_cad_drawings.py       # ezdxf R2018 DXF + PNG dual-output generator (v1.3.0)
│   └── export_control_passes.py       # Blender Clay/AO, Depth & LineArt pass exporter (v1.3.0)
└── assets/
    ├── logo.png                       # Transparent square plugin icon
    └── MyBlenderLibrary/              # 18 PBR materials, 4 lighting rigs, 5 IES, tree Gobo, book covers
```

---

## 🚀 3-Minute Quick Start (Windows 10/11)

### Prerequisites
- **Google Chrome** (official desktop install)
- A **Google account** with access to [Google Flow](https://flow.google.com) *(standard accounts support free image generation & **2K** upscaling; Ultra plans unlock **4K**)*
- **Antigravity** installed
- *(Optional)* AutoCAD, SketchUp, or Blender — **not required** if you only want to render from existing clay/white-model screenshots.

### Step 1 — Install the Plugin
Run this single command in PowerShell:

```powershell
git clone https://github.com/wqwin/archviz-studio.git "$env:USERPROFILE\.gemini\config\plugins\archviz-studio"
```

*(Prefer a ZIP? Download the release ZIP and extract the `archviz-studio` folder into `C:\Users\<YourName>\.gemini\config\plugins\`.)*

### Step 2 — Let Your AI Agent Bootstrap Everything
Open **Antigravity** (you'll see **Archviz Studio** under *Customizations → Installed → Plugins*) and send:

> **Initialize the archviz-studio plugin environment and check gflow-cli status.**

The agent will automatically install `uv`, `gflow-cli`, deploy and register the bundled 19 MB Blender material library, configure `gflow` global `.env` defaults, and optionally install AutoCAD / SketchUp / Blender MCPs.

### Step 3 — 2 One-Time Manual Browser Clicks
For account security and copyright compliance, you complete two one-time browser actions:
1. Run `gflow auth login` in PowerShell, sign in to Google Flow, and close the window.
2. Open Flow once using the isolated profile command provided by the agent, upload any test image, accept the one-time **"Rights to use this image"** dialog, and close Chrome.

After that, every `i2i` render, style switch, and 2K/4K upscale runs **100% unattended**.

---

## 🧩 How to Trigger & Use Each Feature

In **Antigravity**, every skill activates automatically when you describe what you want in natural language — or you can run the bundled scripts directly from PowerShell:

| Feature / Skill | How to Trigger in Antigravity (Example Prompt) | Direct CLI / Script (Optional) | Output |
| :--- | :--- | :--- | :--- |
| **Layout-Locked `gflow` Render** (`archviz-gflow`) | *"Render this clay model with `--look bluehour`, keep 100% of furniture, upscale to 2K, and run 1:1 Self-QA."* | `gflow generate ...` (via `archviz-gflow` MCP) | 2K/4K PNG + 1:1 macro QA crops |
| **Interior Design & Ergonomic Audit** (`archviz-design-guardrails`) | *"Audit this living room/kitchen layout for ergonomics, lighting glare, appliance clearances, and low-maintenance pitfalls — explain why."* | Automatic whenever planning layouts or cabinetry | Ergonomic & MEP audit + plain-language rationales |
| **Spatial Clearance & Contractor BoM** (`archviz-bom-clearance`) | *"Run a spatial clearance check and export a contractor BoM/QTO schedule from `scene.blend`."* | `blender -b --factory-startup --python scripts/bom_and_clearance.py -- --blend scene.blend --out-dir out/` | `clearance_report.json`, `bom_schedule.csv`, `bom_report.md` |
| **Vector R2018 DXF + PNG Drawings** (`archviz-cad-drawings`) | *"Generate MEP, tiling, reflected ceiling, and elevation CAD drawings (`.dxf` + PNG) for a `4150×5000×2800` living room."* | `uv run --with ezdxf --with matplotlib python scripts/generate_cad_drawings.py --out-dir out/ --width 4150 --depth 5000 --height 2800` | 4 audited R2018 `.dxf` files + 4 PNG previews |
| **Multi-Channel Control Passes** (`export_control_passes.py`) | *"Export camera-locked Clay/AO, Depth, and LineArt passes from `scene.blend` before running i2i restyling."* | `blender -b --factory-startup --python scripts/export_control_passes.py -- --blend scene.blend --out-dir passes/` | `pass_clay_ao.png`, `pass_depth.png`, `pass_lineart.png` |
| **Blender 5.x PBR & Lighting Library** (`archviz-blender-craft`) | *"Swap the coffee table to Calacatta Viola marble (`02 宝格丽紫奢石`) and sofa to bouclé (`10 羊羔绒`) in Blender."* | Registered automatically in Blender Asset Browser as `知末风自建素材库` | 18 PBR materials + 4 lighting rigs + 5 IES |

---

## 💬 Starter Prompts

Drop your latest white/clay model (`白模`) or 3D viewport screenshot into Antigravity and try:

- **Daylight Editorial Render**:
  > Render this clay model in warm modern wabi-sabi daylight (cream limewash plaster, herringbone light oak floor, Calacatta Viola marble coffee table). Strictly preserve every piece of furniture and opening, upscale to 2K, and run the 1:1 pixel Self-QA.
- **Blue Hour Atmosphere**:
  > Keep 100% of the furniture and layout from this reference unchanged. Re-render in Blue Hour twilight (7800K deep blue dusk outside, 2800K continuous warm indirect cove lighting inside), upscale to 2K, and pass 1:1 Self-QA.
- **Material Swap Only**:
  > Lock the exact room layout and lounge chair position. Swap only the coffee table to mid-century burl wood veneer and the TV console to smoked walnut, then render at 2K with Self-QA.

---

## 📄 License

[MIT License](LICENSE) © 2026 [wqwin](https://github.com/wqwin).
Built on top of the open-source ecosystem including [`ffroliva/gflow-cli`](https://github.com/ffroliva/gflow-cli), [`arjun988/blender-skills`](https://github.com/arjun988/blender-skills), and [`ahujasid/mcp-for-blender`](https://github.com/ahujasid/mcp-for-blender).
