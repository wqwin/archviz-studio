"""Headless Blender 5.x script to export camera-locked multi-channel control passes.

Exports three aligned control pass PNGs from an existing .blend file without
modifying the original .blend file:
  - pass_clay_ao.png : Raytraced Ambient Occlusion (clay geometry lock)
  - pass_depth.png   : Normalized inverted Z-depth (near=white, far=black)
  - pass_lineart.png : Normal+Depth Sobel architectural line art on white

Usage:
  blender --background --factory-startup --python export_control_passes.py -- \
    --blend scene.blend --out-dir ./passes --width 960 --height 540 --samples 16
"""

import argparse
import glob
import os
import sys

import bpy


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description="Export camera-locked Clay/AO, Depth, and LineArt passes from a .blend file."
    )
    parser.add_argument("--blend", required=True, help="Path to input .blend file.")
    parser.add_argument("--out-dir", required=True, help="Directory for output PNG passes.")
    parser.add_argument("--width", type=int, default=960, help="Render width in pixels.")
    parser.add_argument("--height", type=int, default=540, help="Render height in pixels.")
    parser.add_argument("--samples", type=int, default=16, help="Cycles render samples.")
    return parser.parse_args(argv)


def configure_cycles_device(scene: bpy.types.Scene) -> None:
    """Prefer OptiX/CUDA GPU if available, otherwise fall back to CPU."""
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for compute_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = compute_type
                prefs.get_devices()
                gpu_devices = [d for d in prefs.devices if d.type == compute_type]
                if gpu_devices:
                    for d in prefs.devices:
                        d.use = d.type == compute_type
                    scene.cycles.device = "GPU"
                    return
            except Exception:
                continue
    except Exception:
        pass
    scene.cycles.device = "CPU"


def create_clay_override_material() -> bpy.types.Material:
    """Create a denoised local-AO clay material (1.2m radius) for pass_clay_ao."""
    mat = bpy.data.materials.new("ArchvizClayOverride")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 1.2
    ao.inputs["Color"].default_value = (0.92, 0.92, 0.92, 1.0)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(ao.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def build_compositor_graph(scene: bpy.types.Scene, out_dir: str) -> None:
    """Create a Blender 5.x compositor node group outputting all 3 control passes."""
    ng = bpy.data.node_groups.new("ControlPassesComp", "CompositorNodeTree")
    scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-500, 0)

    # 1. Depth: Normalize -> Invert (near=white, far=black)
    norm_depth = ng.nodes.new("CompositorNodeNormalize")
    norm_depth.location = (-220, 60)
    ng.links.new(rl.outputs["Depth"], norm_depth.inputs["Value"])

    inv_depth = ng.nodes.new("CompositorNodeInvert")
    inv_depth.location = (20, 60)
    inv_depth.inputs["Factor"].default_value = 1.0
    inv_depth.inputs["Invert Color"].default_value = True
    inv_depth.inputs["Invert Alpha"].default_value = False
    ng.links.new(norm_depth.outputs["Value"], inv_depth.inputs["Color"])

    # 2. LineArt: Sobel edge detection on Normal + Depth -> BW -> Gain -> Invert
    sobel_norm = ng.nodes.new("CompositorNodeFilter")
    sobel_norm.location = (-220, -160)
    sobel_norm.inputs["Type"].default_value = "Sobel"
    sobel_norm.inputs["Factor"].default_value = 1.0
    ng.links.new(rl.outputs["Normal"], sobel_norm.inputs["Image"])

    bw_norm = ng.nodes.new("CompositorNodeRGBToBW")
    bw_norm.location = (-20, -160)
    ng.links.new(sobel_norm.outputs["Image"], bw_norm.inputs["Image"])

    sobel_depth = ng.nodes.new("CompositorNodeFilter")
    sobel_depth.location = (-220, -340)
    sobel_depth.inputs["Type"].default_value = "Sobel"
    sobel_depth.inputs["Factor"].default_value = 1.0
    ng.links.new(norm_depth.outputs["Value"], sobel_depth.inputs["Image"])

    bw_depth = ng.nodes.new("CompositorNodeRGBToBW")
    bw_depth.location = (-20, -340)
    ng.links.new(sobel_depth.outputs["Image"], bw_depth.inputs["Image"])

    depth_boost = ng.nodes.new("ShaderNodeMath")
    depth_boost.location = (160, -340)
    depth_boost.operation = "MULTIPLY"
    depth_boost.use_clamp = True
    depth_boost.inputs[1].default_value = 4.0
    ng.links.new(bw_depth.outputs["Val"], depth_boost.inputs[0])

    edge_max = ng.nodes.new("ShaderNodeMath")
    edge_max.location = (340, -220)
    edge_max.operation = "MAXIMUM"
    edge_max.use_clamp = True
    ng.links.new(bw_norm.outputs["Val"], edge_max.inputs[0])
    ng.links.new(depth_boost.outputs["Value"], edge_max.inputs[1])

    edge_gain = ng.nodes.new("ShaderNodeMath")
    edge_gain.location = (520, -220)
    edge_gain.operation = "MULTIPLY"
    edge_gain.use_clamp = True
    edge_gain.inputs[1].default_value = 2.0
    ng.links.new(edge_max.outputs["Value"], edge_gain.inputs[0])

    inv_line = ng.nodes.new("CompositorNodeInvert")
    inv_line.location = (700, -220)
    inv_line.inputs["Factor"].default_value = 1.0
    inv_line.inputs["Invert Color"].default_value = True
    inv_line.inputs["Invert Alpha"].default_value = False
    ng.links.new(edge_gain.outputs["Value"], inv_line.inputs["Color"])

    # 3. Multi-file output node (Blender 5.x file_output_items API)
    out_node = ng.nodes.new("CompositorNodeOutputFile")
    out_node.location = (940, 0)
    out_node.directory = out_dir
    out_node.file_name = ""
    out_node.use_file_extension = True
    out_node.format.media_type = "IMAGE"
    out_node.format.file_format = "PNG"
    out_node.format.color_mode = "RGB"
    out_node.format.color_depth = "8"

    out_node.file_output_items.clear()
    for pass_name in ("pass_clay_ao", "pass_depth", "pass_lineart"):
        out_node.file_output_items.new("RGBA", pass_name)

    ng.links.new(rl.outputs["Image"], out_node.inputs["pass_clay_ao"])
    ng.links.new(inv_depth.outputs["Color"], out_node.inputs["pass_depth"])
    ng.links.new(inv_line.outputs["Color"], out_node.inputs["pass_lineart"])


def normalize_output_filenames(out_dir: str, pass_names: tuple[str, ...]) -> None:
    """Rename Blender's frame-suffixed outputs (e.g. pass_depth0001.png) to exact names."""
    for name in pass_names:
        target = os.path.join(out_dir, f"{name}.png")
        matches = sorted(glob.glob(os.path.join(out_dir, f"{name}*.png")))
        numbered = [m for m in matches if os.path.abspath(m) != os.path.abspath(target)]
        if numbered:
            if os.path.exists(target):
                os.remove(target)
            os.replace(numbered[-1], target)
        if not os.path.exists(target) or os.path.getsize(target) == 0:
            raise RuntimeError(f"Expected control pass missing or empty: {target}")


def main() -> None:
    args = parse_args()
    blend_path = os.path.abspath(args.blend)
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    if scene.camera is None:
        cameras = [obj for obj in scene.objects if obj.type == "CAMERA"]
        if not cameras:
            raise RuntimeError(f"No camera found in {blend_path}")
        scene.camera = cameras[0]

    configure_cycles_device(scene)
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.use_freestyle = False
    scene.render.use_compositing = True

    # Standard color management prevents Filmic/AgX from dimming pure white/depth
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    view_layer = bpy.context.view_layer
    view_layer.use_pass_z = True
    view_layer.use_pass_normal = True
    view_layer.material_override = create_clay_override_material()

    build_compositor_graph(scene, out_dir)

    bpy.ops.render.render(write_still=False)
    normalize_output_filenames(out_dir, ("pass_clay_ao", "pass_depth", "pass_lineart"))
    print(f"Exported control passes to: {out_dir}")


if __name__ == "__main__":
    main()
