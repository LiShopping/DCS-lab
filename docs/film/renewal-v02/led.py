"""Original emission plate, 3.95 x 2.8 m unwrapped. The live nucleus is projected in the player."""

import bpy
import numpy as np


def substrate(material):
    w, h = 1024, 726
    img = bpy.data.images.new("模型 · 星场", width=w, height=h, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    px = np.zeros((h, w, 4), dtype="f")
    y, x = np.mgrid[-1.4 : 1.4 : complex(h), -1.975 : 1.975 : complex(w)].astype("f")
    y = y - 0.10
    radius = np.hypot(x, y)
    px[:, :, :3] = [0.0008, 0.004, 0.018]
    px[:, :, 3] = 1

    def add(field, rgb):
        px[:, :, :3] += field[:, :, None] * np.array(rgb, np.float32)

    add(np.exp(-2.4 * radius**2), (0.004, 0.042, 0.149))
    add(np.exp(-(((radius - 0.63) / 0.125) ** 2)), (0.009, 0.046, 0.16))
    add(np.exp(-((y + 1.22) ** 2 / 0.12 + x * x * 1.2)), (0.016, 0.028, 0.10))
    # Filaments continue round both corners. Keep the centre clear for the rotating cell.
    outer = np.clip((abs(x) - 0.42) / 0.38, 0, 1)
    for i in range(23):
        a = (i - 11) / 11
        line = (
            0.24 * np.sin(3.2 * x + 0.4)
            + a * (0.14 + 0.18 * np.sin(3.9 * x + 0.55))
            + 0.04 * np.sin(6 * x + 2.1 * a)
            - 0.075
        )
        delta = abs(y - line)
        weight = (
            np.exp(-((delta / 0.004) ** 2)) * 0.46
            + np.exp(-((delta / 0.043) ** 2)) * 0.027
        )
        add(outer * weight, (0.026, 0.65 if i % 3 else 0.27, 1.9))
    rng = np.random.default_rng(53)
    for i in range(3900):
        u, v = rng.uniform(-1.97, 1.97), rng.uniform(-1.49, 1.29)
        if i > 1880:
            v = 0.235 * np.sin(3.2 * u + 0.4) - 0.075 + rng.normal(0, 0.122)
        if np.hypot(u, v) < 0.61:
            continue
        amp = rng.uniform(0.13, 0.93) ** 3
        j = int((u + 1.975) * w / 3.95)
        k = int((v + 1.5) * h / 2.8)
        if 10 < j < w - 10 and 10 < k < h - 10:
            a = rng.uniform(0.52, 1.98)
            dy, dx = np.mgrid[-7:8, -7:8]
            d = dx**2 + dy**2
            pixel = (np.exp(-d / a**2) + 0.056 * np.exp(-d / 24.0)) * (amp * 2.8)
            px[k - 7 : k + 8, j - 7 : j + 8, :3] += pixel[:, :, None] * np.array(
                [0.17, 0.67, 1.5]
            )
    img.pixels.foreach_set(px.ravel())
    img.update()
    tex = next(n for n in material.node_tree.nodes if n.type == "TEX_IMAGE")
    tex.image = img
    return img
