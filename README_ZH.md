<div align="center">

<img src="assets/logo.png" alt="Archviz Studio Logo" width="140" />

# Archviz Studio

**面向 Antigravity 的室内与建筑 AI 效果图工作台**

*把 CAD 图纸、白模 / 灰模一键变成《安邸 AD》级 2K/4K 实景摄影效果图 —— 零容忍图纸锁形 · 内置 18 套知末风 PBR 材质库 · 1:1 原生像素自动质检*

<p>
  <a href="README.md"><img src="https://img.shields.io/badge/Docs-English-blue?style=flat-square" alt="English" /></a>
  <img src="https://img.shields.io/badge/Antigravity-Plugin%20v1.3.0-111827?style=flat-square" alt="Antigravity Plugin" />
  <img src="https://img.shields.io/badge/平台-Windows%2010%2F11-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/高清输出-支持%202K%20%2F%204K-D97706?style=flat-square" alt="2K/4K" />
  <img src="https://img.shields.io/badge/Blender%20素材库-18%20套PBR%20%2B%204%20套灯光-EA7600?style=flat-square" alt="Blender PBR Library" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/开源协议-MIT-16A34A?style=flat-square" alt="MIT License" /></a>
</p>

[English](README.md) · [简体中文](README_ZH.md)

</div>

---

## ✨ 为什么做 Archviz Studio？

很多 AI 室内出图工具乍一看很漂亮，但一放大给甲方看就翻车：**单人椅凭空消失、门窗扇数变了、木柜台面长出塑料斑马纹、抱枕像瓦楞纸……**

**Archviz Studio** 把整套专业室内表现工作流封装成了一个开箱即用的 **Antigravity 原生插件**：

- **出图前空间家具台账 + 零容忍图纸锁形（一票否决）**：内置全局强制质检规则（`rules/AGENTS.md`）。渲染前先对图纸/白模做全量空间与家具清点（标注尺寸优先于像素比例）；交付前自动生成左右对比拼图并逐物核对——**只要漏掉、多出或挪动任何一件家具，自动判 NO-SHIP 并返工重渲**。
- **5 套标准化光影预设（`--look`）**：同一机位一键无损切换 `daylight`（自然日景）、`bluehour`（蓝调时刻）、`golden_afternoon`（午后斜阳）、`overcast_soft`（阴天柔光）、`warm_night`（暖灯夜景），色温与光比高度可控。
- **1:1 原生像素微距自动质检**：凡是 `≥ 1920px` 的高清成图，AI 都会用 Pillow 按 100% 原生像素自动切出 4~6 组关键特写（沙发抱枕、茶几摆件、单椅落地、木皮柜体、吊顶灯槽），按 9 大维度红队打分，任何一项 `< 8/10` 自主精修后再交付。
- **基于 Google Flow (`gflow-cli`) 的锁形出图与 2K/4K 扩图**：调用 Nano Banana 2.1 `i2i` 垫图渲染，自动配置好防卡顿排队锁与项目复用。
- **内置 19 MB《知末风自建素材库》+ Blender 5.x 避坑手册**：18 套建筑 PBR 材质 + 4 套建筑灯光预设 + 5 个 IES + 树影 Gobo，并内置 `AgX` 与 `Khronos PBR Neutral` 色彩保真指南、低采样草图迭代流及 8GB 显卡防爆显存规范。
- **实用室内设计避坑红线（`archviz-design-guardrails`）**：覆盖空间人体工学尺寸、嵌入式家电预留、亮光砖+无主灯防眩避雷、厨卫台盆场景区分与去家务化设计，并在你追问时清晰讲透每一条设计背后的生活与工程原因。
- **空间过道自动校验 + 施工级采购清单（`archviz-bom-clearance`，v1.3.0 新增）**：自动读取 Blender 场景包围盒检查主通道净宽（`≥ 60 cm`）与层高，并一键导出带 **1688 / 淘宝 / 京东 / PolyHaven** 采购栏位的 `bom_schedule.csv` 与 `bom_report.md`。
- **真矢量 CAD `.dxf` + PNG 双输出施工图（`archviz-cad-drawings`，v1.3.0 新增）**：基于 `ezdxf` 一键生成水电、地面铺贴、吊顶、立面 4 套标准 R2018 图层 `.dxf` 矢量施工图（带连续尺寸标注链与 `audit()` 零报错校验）及配套 PNG 审图件。
- **多通道控图（Clay / Depth / LineArt）+ 3DGS 漫游交付（`export_control_passes.py`，v1.3.0 新增）**：从 Blender 后台无损导出相机锁定的白模 AO、深度图与线稿图，用于极高锁形率 `i2i`/ControlNet 渲染，并支持 PlanarGS / SuperSplat 网页端 3D 漫游交付。
- **可选打通 AutoCAD / SketchUp / Blender**：按需一键挂载三大专业软件 MCP（自动隔离端口避免冲突）。

---

## 🖼️ 真实出图效果展示

| 1. 输入：白模基准图（`白模`） | 2. 日景自然光出图（`gflow i2i`） | 3. 蓝调时刻 2K 精修 + 1:1 质检 |
| :---: | :---: | :---: |
| <img src="assets/showcase/01_clay_model.jpg" alt="白模基准" width="320" /> | <img src="assets/showcase/02_daylight_render.jpg" alt="日景效果图" width="320" /> | <img src="assets/showcase/03_bluehour_2k.jpg" alt="蓝调时刻2K效果图" width="320" /> |
| *严格对齐 CAD / SU 空间几何* | *奶油微水泥、宝格丽紫奢石、斑驳树影* | *室外 7800K 暮色 × 室内 2800K 暖光，家具 100% 锁定* |

### 🔍 强制 Self-QA 质检拦截实录（真实缺陷自动修复对比）

交付前每张成图都必须通过 **图纸/白模零容忍核验** + **1:1 原生像素微距切图检查**。以下是 `rules/AGENTS.md` 在真实项目中拦截并修复的两处典型案例：

| 1. 图纸锁形一票否决：漏掉单人皮质转椅 → 100% 锁回原位 |
| :---: |
| <img src="assets/showcase/qa_01_layout_veto_chair.jpg" alt="图纸锁形一票否决：漏掉单人椅修复对比" width="880" /> |
| *早期底图漏掉了干邑皮质单人转椅与柔纱百叶帘，触发 **NO-SHIP 一票否决**，锁定最新完整图纸布局重渲后全部家具 100% 原位还原。* |

| 2. 1:1 原生像素微距质检：电视柜程序化假条纹 → 真实哑光木皮 |
| :---: |
| <img src="assets/showcase/qa_02_macro_wood_grain.jpg" alt="1:1微距质检：电视柜程序化条纹修复为真实木纹" width="880" /> |
| *缩略图里几乎看不出的细节，在 2K 原图 1:1 放大切图下暴露出电视柜台面继承了 CG 程序化斑马条纹（`< 8/10`）；AI 自主触发定向精修将其替换为自然哑光实木木皮（`9.5/10`），同时保持全屋结构纹丝不动。* |

### 内置 Blender 建筑 PBR 材质与灯光图鉴（已随插件打包）

| 18 套建筑 PBR 材质库 | 4 大建筑灯光预设 + 5 个 IES + 树影 Gobo |
| :---: | :---: |
| <img src="assets/MyBlenderLibrary/知末风_18套PBR材质库图鉴.png" alt="18套PBR材质库图鉴" width="440" /> | <img src="assets/MyBlenderLibrary/知末风_4大建筑灯光预设图鉴.png" alt="4大建筑灯光预设图鉴" width="440" /> |

---

## 🚀 3 分钟极简安装教程（面向非计算机专业用户）

### 零、开始前需要准备好的东西（预置条件）
1. **Windows 10 / 11 电脑**（能正常打开 `https://flow.google.com`）
2. **Google Chrome 浏览器**（官方版，https://www.google.com/chrome/）
3. **Google 账号**（能登录 Google Flow；普通账号支持免费生图与 **2K** 扩图，Ultra 订阅支持 **4K**）
4. **Antigravity 客户端**（已安装并登录）
5. *(可选)* AutoCAD、SketchUp、Blender —— **如果只是拿白模/灰模截图给 AI 出效果图，这三个软件完全不用装！**

### 第一步：安装插件到本机
打开 PowerShell，粘贴运行这一行命令（免登录 GitHub 直接拉取）：

```powershell
git clone https://github.com/wqwin/archviz-studio.git "$env:USERPROFILE\.gemini\config\plugins\archviz-studio"
```

*(或使用离线压缩包：将 `archviz-studio-v1.3.0.zip` 解压到 `C:\Users\<你的用户名>\.gemini\config\plugins\`，确保路径为 `...\plugins\archviz-studio\plugin.json`。)*

### 第二步：让 AI 自动装完所有底层工具
打开 **Antigravity**（在 `Customizations → Installed → Plugins` 里就能看到 **Archviz Studio**），直接发一句话：

> **帮我初始化 archviz-studio 插件环境并检查 gflow-cli 状态**

AI 会自动运行内置脚本，帮你装好 `uv`、`gflow-cli`、部署并注册 19 MB 知末风 Blender 材质灯光库、写好防卡顿 `.env` 配置，并按需安装 AutoCAD / SketchUp / Blender MCP。

### 第三步：必须由你本人手动点的 2 次鼠标（每台电脑只需做一次）
1. **登录 Google Flow 账号**：在 PowerShell 运行 `gflow auth login`，在弹出的 Chrome 里登录你的 Google 账号后关闭窗口。
2. **点一次上传版权确认框**：按 AI 给你的专属 Chrome 命令打开一次 Flow 项目页，随便上传一张图，点掉 **“Rights to use this image”** 确认弹窗，然后关闭该 Chrome 窗口。

完成后，以后所有“白模出效果图 / 换风格 / 2K~4K 扩图 / 1:1 质检”全部**全自动运行**！

---

## 🧩 全功能怎么触发与使用（一句话指令 + 命令行）

在 **Antigravity** 里，你不需要记任何复杂命令——**直接用中文说出需求就会自动触发对应技能**；如果你想手动跑脚本，也可以直接用下面的命令行：

| 功能模块（对应 Skill） | 在 Antigravity 里怎么一句话触发 | 手动命令行运行（可选） | 生成结果 |
| :--- | :--- | :--- | :--- |
| **白模/灰模锁形渲染与换光影**（`archviz-gflow`） | *“按这张白模图用 `--look bluehour` 出 2K 蓝调时刻效果图，100% 保留家具并做 1:1 像素质检。”* | 通过 `archviz-gflow` MCP 自动调用 `gflow` | 2K/4K 效果图 + 1:1 微距质检图 |
| **室内人体工学与避坑体检**（`archviz-design-guardrails`） | *“帮我按人体工学、防眩光、嵌入式家电预留和去家务化原则审查这套户型/柜体，并告诉我原因。”* | 规划布局、水电、定制柜时自动激活 | 避坑清单 + 通俗原理解释 |
| **空间碰撞校验 + 施工采购清单 BoM**（`archviz-bom-clearance`） | *“帮我检测 `客厅.blend` 的家具过道净宽，并导出一份带 1688/淘宝参考的施工采购清单。”* | `blender -b --factory-startup --python scripts/bom_and_clearance.py -- --blend 场景.blend --out-dir out/` | `clearance_report.json`、`bom_schedule.csv`、`bom_report.md` |
| **真矢量 CAD `.dxf` + PNG 施工图**（`archviz-cad-drawings`） | *“根据效果图，出一套 `4150×5000×2800` 客厅的水电、铺砖、吊顶、立面 `.dxf` 矢量施工图和 PNG 预览。”* | `uv run --with ezdxf --with matplotlib python scripts/generate_cad_drawings.py --out-dir out/ --width 4150 --depth 5000 --height 2800` | 4 套零报错 R2018 `.dxf` + 4 张 PNG 审图件 |
| **多通道控图（白模/深度/线稿）**（`export_control_passes.py`） | *“先从 `客厅.blend` 导出 Clay 白模、Depth 深度图和 LineArt 线稿图，再用来做锁形重绘。”* | `blender -b --factory-startup --python scripts/export_control_passes.py -- --blend 场景.blend --out-dir passes/` | `pass_clay_ao.png`、`pass_depth.png`、`pass_lineart.png` |
| **Blender 自建材质灯光库调用**（`archviz-blender-craft`） | *“把客厅茶几换成素材库里的宝格丽紫奢石，沙发换成羊羔绒，切一套小山丘射灯渲染。”* | 已自动挂载进 Blender 资产浏览器 `知末风自建素材库` | 18 套 PBR 材质 + 4 套灯光 + 5 个 IES |

---

## 💬 日常一句话出图模板

直接把你的 **最新完整白模/灰模图** 拖进 Antigravity 对话框：

- **日景自然光**：
  > 按这张白模图，用 `gflow-cli` 生成一张现代侘寂风日景自然光效果图（奶油微水泥、浅木人字拼、宝格丽紫奢石茶几），严格保留图里所有家具和位置，然后扩图到 2K 并按质检手册做 1:1 局部质检。
- **蓝调时刻**：
  > 保持这张图里所有家具和布局 100% 不变，用 `gflow-cli` 换成高级蓝调时刻（室外 7800K 暮色蓝、室内 2800K 暖光灯槽），扩图到 2K 并过 1:1 像素质检。
- **只换材质不动布局**：
  > 锁定这张图里所有家具、单椅和门窗位置，只把茶几换成中古树瘤木皮，电视柜换成烟熏黑胡桃木，用 `gflow-cli` 重新渲染并质检。

---

## 🛠️ 常见问题速查

| 现象 | 原因 | 解决办法 |
| :--- | :--- | :--- |
| 提示 `4K upscale requires a Flow Ultra subscription` | 当前账号不是 Ultra 订阅 | 正常现象，AI 会自动切换为 **2K** 扩图（`2752 × 1536`）。 |
| 提示 `MediaUploadRejectedError` | 尚未在专属窗口点掉首次上传版权确认 | 按第三步第 2 条打开专属窗口传图点同意后关闭窗口重试。 |
| 提示 `ProfileLockedError` | `gflow` 专属 Chrome 窗口还开着 | 关闭该 Chrome 窗口即可继续。 |

---

## 📄 开源协议

[MIT License](LICENSE) © 2026 [wqwin](https://github.com/wqwin)
