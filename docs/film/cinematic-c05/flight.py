"""Shot 18 → 19. Sample the incoming camera and two-plane reveal used by C05."""

import csv
import math
import sys
from bisect import bisect_left

# Seconds on the film clock and the original 3D camera clock.
KEYS = (
    (0, 0), (1.93, 1.95), (2.52, 2.51), (2.9, 2.98), (3.36, 3.39), (3.99, 3.89),
    (4.55, 4.46), (5.23, 5.75), (5.93, 6.52), (6.51, 7.21), (7.31, 8.04),
    (7.95, 8.69), (416 / 48, 452 / 48), (10.5, 11.25),
)
TIMES, CAMERA = zip(*KEYS)


def slopes():
    """Monotone cubic Hermite interpolation. The shot never reverses."""
    h = [b - a for a, b in zip(TIMES, TIMES[1:])]
    g = [(b - a) / dt for (a, b), dt in zip(zip(CAMERA, CAMERA[1:]), h)]
    yield g[0]
    for i in range(1, len(g)):
        a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        yield (a + b) / (a / g[i - 1] + b / g[i])
    yield g[-1]


SLOPES = tuple(slopes())


def clock(seconds):
    j = max(0, min(len(KEYS) - 2, bisect_left(TIMES, seconds) - 1))
    h = TIMES[j + 1] - TIMES[j]
    p = min(1, max(0, (seconds - TIMES[j]) / h))
    base = CAMERA[j] + (CAMERA[j + 1] - CAMERA[j]) * p * p * (3 - 2 * p)
    return base + h * p * (1 - p) * ((1 - p) * SLOPES[j] - p * SLOPES[j + 1])


def ramp(start, end, t):
    u = min(1, max(0, (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


def pose(t):
    u = min(1, max(0, (t + 0.38) / 2.96))
    move = u**3 * (10 + u * (6 * u - 15))
    return (1385.0, 1385 + 3490 * (1 - move), -0.155 * (1 - move),
            960 - 52 * (1 - move), 378 + 64 * math.sin(math.pi * move))


def warp(t, depth):
    """Inverse projection coefficients for the glass (0) and interior (294)."""
    f, distance, yaw, x, y = pose(t)
    co, si = math.cos(yaw), math.sin(yaw)
    a, b = co + x * si / f, -si / f
    scale = (distance + depth) / (f + depth)
    values = (960 * b + scale, 0, 960 * a - x * scale, 378 * b, scale * co,
              378 * a - y * scale * co, b, 0)
    return tuple(v / a for v in values)


def sample(frame):
    """Lab-local, zero-based frame. The static reading hold lasts 96 extra frames."""
    if frame not in range(1629, 1776):
        raise ValueError("Frame outside the incoming shot")
    t = clock((frame - 1272 - 96) / 48) - 5.75
    f, distance, yaw, x, y = pose(t)
    slots = [x + u * f * math.cos(yaw) / (distance + u * math.sin(yaw)) for u in (-66, 0, 66)]
    return (frame, t, distance, yaw, x, y, *slots, ramp(0.24, 2.54, t), ramp(1.48, 3.23, t))


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("frame time depth yaw x y left middle right cabinet backdrop".split())
    for index in range(1629, 1776):
        writer.writerow([round(v, 6) for v in sample(index)])
