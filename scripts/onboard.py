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
    render.resolution_x, render.resolution_y = 1000, 800
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"
    render.use_stamp = False
    render.use_single_layer = True
    scene.cycles.samples = 6
    for name, filename in (("01 · 规划展示", "01-plan.png"), ("02 · 空架对照", "02-rack.png")):
        bpy.context.window.view_layer = scene.view_layers[name]
        for layer in scene.view_layers:
            layer.use = layer.name == name
        bpy.context.view_layer.update()
        target = folder / filename
        render.filepath = str(target)
        result = bpy.ops.render.render(layer=name, write_still=True)
        if "FINISHED" not in result or not target.is_file() or not target.stat().st_size:
            raise RuntimeError(f"No preview for {name}")
        print("PREVIEW", name, target.relative_to(here.parent))

    print("READY", bpy.app.version_string, "Two previews saved locally.")


if __name__ == "__main__":
    main()
