"""Validate the public assembly, then render two local previews without saving the scene."""
from pathlib import Path
import runpy
import tempfile

import bpy


def main():
    if not bpy.app.background:
        raise RuntimeError("Run this check in Blender background mode, as described in README.md")

    here = Path(__file__).resolve().parent
    # Run the same checks as a model PR before creating any output.
    runpy.run_path(str(here / "check_scene.py"), run_name="__main__")
    scene = bpy.context.scene
    output = here.parent / "renders"
    output.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="onboarding-", dir=output))
    render = scene.render
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"
    render.use_stamp = False
    render.use_single_layer = True
    scene.cycles.samples = 6
    # Two cameras, one current layout. The top view is framed for a portrait image.
    top = bpy.data.objects["02 · 顶视核对"]
    top.location = (5, 6.5, 26)
    top.rotation_euler = (0, 0, 0)
    top.data.ortho_scale = 14.1
    for camera, filename, width, height in (
        (bpy.data.objects["01 · 轴测预览"], "01-overview.png", 1000, 800),
        (top, "02-top.png", 800, 1024),
    ):
        scene.camera = camera
        render.resolution_x, render.resolution_y = width, height
        bpy.context.view_layer.update()
        target = folder / filename
        render.filepath = str(target)
        result = bpy.ops.render.render(write_still=True)
        if "FINISHED" not in result or not target.is_file() or not target.stat().st_size:
            raise RuntimeError(f"No preview for {camera.name}")
        print("PREVIEW", camera.name, target.relative_to(here.parent))

    print("READY", bpy.app.version_string, "Two previews saved locally.")


if __name__ == "__main__":
    main()
