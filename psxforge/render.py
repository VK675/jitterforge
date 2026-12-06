"""Tiny software rasterizer (numpy + Pillow): multi-view preview sheets and turntable GIFs.

The preview is how Claude *sees* the model it wrote, so it favours clarity: flat shading, dark edges
between triangles, a metre grid on the ground and the same scale in every view.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG = np.array([38, 36, 44], float)
GRID = np.array([62, 60, 72], float)
GRID_MAJOR = np.array([88, 85, 100], float)


def _rot(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    cy, sy, cp, sp = math.cos(y), math.sin(y), math.cos(p), math.sin(p)
    ry = np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])   # turn the model by -yaw = camera orbits +yaw
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return rx @ ry


def render(tris, colors, glow, yaw=30, pitch=20, size=384, center=(0, 0, 0), radius=1.0, edges=True,
           grid=True, fill=0.8):
    """tris (m,3,3) world positions, colors (m,3) 0..1, glow (m,) bool -> uint8 image (size, size, 3)."""
    R = _rot(yaw, pitch)
    scale = size * fill / (2 * radius)
    c = np.asarray(center, float)
    P = (tris - c) @ R.T
    sx = size / 2 + P[..., 0] * scale
    sy = size / 2 - P[..., 1] * scale
    z = P[..., 2]

    img = np.empty((size, size, 3), float)
    img[:] = BG
    if grid:
        _ground(img, R, c, scale, size)
    zbuf = np.full((size, size), -np.inf)
    ids = np.full((size, size), -1, int)

    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    n = np.cross(e1, e2)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    light = np.array([-0.45, 0.65, 0.6])
    light /= np.linalg.norm(light)
    shade = 0.42 + 0.58 * np.clip(n @ light, 0, 1)
    rgb = np.where(glow[:, None], colors, colors * shade[:, None]) * 255

    for t in np.nonzero(n[:, 2] > 1e-9)[0]:  # back-face culling: inside-out parts show as holes
        x0, x1 = int(max(sx[t].min(), 0)), int(min(math.ceil(sx[t].max()), size - 1))
        y0, y1 = int(max(sy[t].min(), 0)), int(min(math.ceil(sy[t].max()), size - 1))
        if x0 > x1 or y0 > y1:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, bx, cx), (ay, by, cy) = sx[t], sy[t]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        zz = w0 * z[t, 0] + w1 * z[t, 1] + w2 * z[t, 2]
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        win = inside & (zz > sub)
        sub[win] = zz[win]
        img[y0:y1 + 1, x0:x1 + 1][win] = rgb[t]
        ids[y0:y1 + 1, x0:x1 + 1][win] = t

    if edges:
        edge = np.zeros_like(ids, bool)
        edge[:, :-1] |= ids[:, :-1] != ids[:, 1:]
        edge[:-1, :] |= ids[:-1, :] != ids[1:, :]
        edge &= ids >= 0
        img[edge] *= 0.62
    return img.clip(0, 255).astype(np.uint8)


def _ground(img, R, c, scale, size):
    """Draw a 0.25 m grid (1 m lines brighter) on y = 0 behind the model."""
    gy, gx = np.mgrid[0:size, 0:size] + 0.5
    vx, vy = (gx - size / 2) / scale, (size / 2 - gy) / scale
    Rt = R.T  # view -> world
    d = Rt[:, 2]          # view direction (view +z) in world
    if abs(d[1]) < 0.05:  # side-on: just a ground line
        o = np.stack([vx, vy, np.zeros_like(vx)], -1) @ Rt.T + c
        img[np.abs(o[..., 1]) < 0.5 / scale] = GRID_MAJOR
        return
    o = np.stack([vx, vy, np.zeros_like(vx)], -1) @ Rt.T + c
    t = -o[..., 1] / d[1]
    w = o + t[..., None] * d
    for step, col, thick in ((0.25, GRID, 0.6), (1.0, GRID_MAJOR, 0.9)):
        fx = np.abs((w[..., 0] / step + 0.5) % 1 - 0.5) * step
        fz = np.abs((w[..., 2] / step + 0.5) % 1 - 0.5) * step
        line = (np.minimum(fx, fz) < thick / scale) & (np.abs(w[..., 0]) < 3) & (np.abs(w[..., 2]) < 3)
        img[line] = col


def _font(px):
    try:
        return ImageFont.load_default(size=px)
    except TypeError:
        return ImageFont.load_default()


VIEWS = [("FRONT", 0, 0), ("RIGHT SIDE", -90, 0), ("3/4 FRONT", 35, 25), ("3/4 BACK", 215, 25)]


def sheet(tris, colors, glow, center, radius, title, path, cell=384):
    """2x2 preview sheet with labels and a footer line."""
    out = Image.new("RGB", (cell * 2, cell * 2 + 30), tuple(int(x) for x in BG))
    d = ImageDraw.Draw(out)
    f, fs = _font(15), _font(14)
    for k, (label, yaw, pitch) in enumerate(VIEWS):
        im = Image.fromarray(render(tris, colors, glow, yaw, pitch, cell, center, radius))
        x, y = (k % 2) * cell, (k // 2) * cell
        out.paste(im, (x, y))
        d.text((x + 8, y + 6), label, fill=(200, 196, 210), font=f)
    d.line([(cell, 0), (cell, cell * 2)], fill=(20, 19, 24), width=2)
    d.line([(0, cell), (cell * 2, cell)], fill=(20, 19, 24), width=2)
    d.text((8, cell * 2 + 7), title, fill=(220, 216, 228), font=fs)
    out.save(path)


def turntable(tris, colors, glow, center, radius, path, frames=36, size=320, pitch=18, low_res=2):
    """Looping GIF spinning the model. low_res > 1 renders smaller and upscales with hard pixels (PSX feel)."""
    small = size // low_res
    imgs = []
    for k in range(frames):
        im = render(tris, colors, glow, 30 + 360 * k / frames, pitch, small, center, radius,
                    edges=False, fill=0.85)
        imgs.append(Image.fromarray(im).resize((size, size), Image.NEAREST))
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=60, loop=0, optimize=True)
