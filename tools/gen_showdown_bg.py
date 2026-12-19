#!/usr/bin/env python3
"""首页对峙区背景生成器 —— 生成 public/backgrounds/showdown-space.svg。

风格与 tools/gen_icons.py、tools/gen_characters.py 同源：
全折线、圆用 6-7 顶点多边形、轮廓出头交叉、色块内有蜡笔 Scratch 痕、线宽不均。
种子固定为 'showdown-space-v1'，结果可复现。

用法：python3 tools/gen_showdown_bg.py
"""
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gen_icons import d_of, egg, extend, hatch_strokes, jitter, subdivide  # noqa: E402

OUT = HERE.parent / "public" / "backgrounds" / "showdown-space.svg"
INK = "#4f4c2e"
W, H = 900, 320


def hex2(c):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def darker(c, t=0.3):
    r, g, b = hex2(c)
    ir, ig, ib = hex2(INK)
    return "#%02x%02x%02x" % (round(r + (ir - r) * t), round(g + (ig - g) * t),
                             round(b + (ib - b) * t))


def wobble(pts, rng, amp=4, sub=0.55, close=False, over=3):
    """孩子画法：折线中段偶尔偏一下，收笔出头；close 时画过起点。"""
    line = jitter(subdivide(list(pts), amp * 0.6, rng, sub), amp * 0.5, rng)
    if close and len(line) >= 4:
        line = line + [pts[0], pts[1]]
        line = jitter(line, amp * 0.3, rng)
    elif not close:
        line = extend(line, over, rng, amp)
    return line


def blob(cx, cy, rx, ry, color, rng, n=7, hatch=4, opacity=0.55, amp=5):
    """蜡笔色块：不对称多边形 + 内部 Scratch 痕。"""
    base = egg(cx, cy, rx, ry, n=n, a0=rng.uniform(0, 1))
    grow = rng.uniform(1.0, 1.08)
    dx = rng.choice((-1, 1)) * rng.uniform(1, 4)
    dy = rng.choice((-1, 1)) * rng.uniform(1, 4)
    grown = [(cx + (x - cx) * grow + dx, cy + (y - cy) * grow + dy) for x, y in base]
    line = wobble(grown, rng, amp=amp, close=True)
    out = [f'<path d="{d_of(line, True)}" fill="{color}" opacity="{opacity:.2f}"/>']
    for h in hatch_strokes(base, hatch, rng):
        hj = jitter(subdivide(h, 1.1, rng, 0.65), 0.7, rng)
        out.append(f'<path d="{d_of(hj)}" fill="none" stroke="{darker(color)}" '
                   f'stroke-width="{rng.uniform(2, 3.6):.1f}" opacity="0.45"/>')
    return out


def stroke(pts, color, rng, width=4, amp=3, close=False, over=4, opacity=1.0):
    line = wobble(pts, rng, amp=amp, close=close, over=over)
    return (f'<path d="{d_of(line, close)}" fill="none" stroke="{color}" '
            f'stroke-width="{width:.1f}" stroke-linecap="round" stroke-linejoin="round" '
            f'opacity="{opacity:.2f}"/>')


def star(cx, cy, r, color, rng, points=5, ink=True):
    pts = []
    for i in range(points * 2):
        rad = r if i % 2 == 0 else r * rng.uniform(0.38, 0.52)
        a = -math.pi / 2 + i * math.pi / points + rng.uniform(-0.09, 0.09)
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    shape = wobble(pts, rng, amp=1.8, close=True)
    out = [f'<path d="{d_of(shape, True)}" fill="{color}" opacity="0.95"/>']
    if ink:
        out.append(stroke(pts, INK, rng, width=2.6, amp=1.4, close=True, opacity=0.8))
    return out


def dot(cx, cy, r, color, rng):
    pts = jitter(egg(cx, cy, r, r * rng.uniform(0.85, 1.2), n=6,
                     a0=rng.uniform(0, 1)), r * 0.18, rng)
    return [f'<path d="{d_of(pts, True)}" fill="{color}" opacity="0.9"/>']


def ring(cx, cy, rx, ry, color, rng, front=False):
    """土星环：前半或后半，孩子画的一段段弧。"""
    a0, a1 = (0, math.pi) if front else (math.pi, 2 * math.pi)
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / 7),
            cy + ry * math.sin(a0 + (a1 - a0) * i / 7)) for i in range(8)]
    return stroke(pts, color, rng, width=rng.uniform(5, 7), amp=3.5, over=5)


def planet(cx, cy, r, color, rng, ring_color=None):
    out = []
    if ring_color:
        out.append(ring(cx, cy, r * 1.7, r * 0.52, ring_color, rng, front=False))
    body = egg(cx, cy, r, r * rng.uniform(0.92, 1.05), n=7, a0=rng.uniform(0, 1))
    line = wobble(body, rng, amp=4, close=True)
    out.append(f'<path d="{d_of(line, True)}" fill="{color}" opacity="0.95"/>')
    for h in hatch_strokes(body, 4, rng):
        hj = jitter(subdivide(h, 1.1, rng, 0.6), 0.6, rng)
        out.append(f'<path d="{d_of(hj)}" fill="none" stroke="{darker(color)}" '
                   f'stroke-width="2.6" opacity="0.4"/>')
    out.append(stroke(body, INK, rng, width=3.4, amp=2.6, close=True, opacity=0.8))
    for _ in range(3):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.2, 0.62) * r
        out += dot(cx + d * math.cos(a), cy + d * math.sin(a),
                   r * rng.uniform(0.09, 0.17), darker(color, 0.45), rng)
    if ring_color:
        out.append(ring(cx, cy, r * 1.7, r * 0.52, ring_color, rng, front=True))
    return out


def rocket(cx, cy, s, rng):
    """中央小火箭：不写字，保持对峙区干净。"""
    body = [(cx - 13 * s, cy + 30 * s), (cx - 11 * s, cy - 14 * s),
            (cx, cy - 42 * s), (cx + 11 * s, cy - 14 * s), (cx + 13 * s, cy + 30 * s)]
    fin_l = [(cx - 11 * s, cy + 10 * s), (cx - 28 * s, cy + 30 * s), (cx - 13 * s, cy + 27 * s)]
    fin_r = [(cx + 11 * s, cy + 10 * s), (cx + 28 * s, cy + 30 * s), (cx + 13 * s, cy + 27 * s)]
    flame = [(cx - 8 * s, cy + 30 * s), (cx, cy + 56 * s), (cx + 8 * s, cy + 30 * s)]
    out = []
    out.append(f'<path d="{d_of(wobble(fin_l, rng, 2, close=True), True)}" fill="#ff8fa8" opacity="0.95"/>')
    out.append(f'<path d="{d_of(wobble(fin_r, rng, 2, close=True), True)}" fill="#ff8fa8" opacity="0.95"/>')
    out.append(f'<path d="{d_of(wobble(flame, rng, 3, close=True), True)}" fill="#ffd36b" opacity="0.95"/>')
    out.append(f'<path d="{d_of(wobble(flame, rng, 2, close=True), True)}" fill="#ff9a5c" opacity="0.75"/>')
    out.append(f'<path d="{d_of(wobble(body, rng, 2.5, close=True), True)}" fill="#fff8e9" opacity="0.97"/>')
    out.append(stroke(body, INK, rng, width=3, amp=2, close=True, opacity=0.85))
    out += dot(cx, cy - 8 * s, 8 * s, "#7fd8e8", rng)
    out.append(stroke([(cx - 8 * s, cy + 16 * s), (cx + 8 * s, cy + 16 * s)],
                      "#8ad4bc", rng, width=3, amp=1.4))
    return out


def main():
    rng = random.Random("showdown-space-v1")
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">',
        '<defs>',
        '<linearGradient id="sky" x1="0" y1="0" x2="0.3" y2="1">'
        '<stop offset="0" stop-color="#26245f"/>'
        '<stop offset="0.48" stop-color="#46327f"/>'
        '<stop offset="1" stop-color="#2c6c8f"/></linearGradient>',
        '<radialGradient id="halo"><stop offset="0" stop-color="#fff3b8" stop-opacity="0.48"/>'
        '<stop offset="1" stop-color="#fff3b8" stop-opacity="0"/></radialGradient>',
        '</defs>',
        f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
        '<circle cx="450" cy="160" r="170" fill="url(#halo)"/>',
    ]

    # 蜡笔星云：多层色块叠出缤纷感，低透明度保证角色仍清晰
    nebula = [
        (150, 62, 165, 58, "#ff8fb1", 0.34),
        (360, 36, 175, 48, "#ffc96b", 0.30),
        (650, 70, 180, 62, "#7ee0c0", 0.30),
        (835, 205, 120, 70, "#ff9e7a", 0.30),
        (95, 220, 110, 55, "#9fb9ff", 0.28),
        (445, 225, 190, 46, "#b58bff", 0.24),
    ]
    for cx, cy, rx, ry, col, op in nebula:
        parts += blob(cx, cy, rx, ry, col, rng, hatch=3, opacity=op, amp=9)

    # 手绘轨道线：三条歪斜弧线穿过画面
    for i, (cy, col) in enumerate([(112, "#ffe08a"), (170, "#8ad4bc"), (232, "#ff9ec4")]):
        pts = [(x + rng.uniform(-4, 4), cy + 34 * math.sin(math.pi * x / W) + rng.uniform(-5, 5))
               for x in range(20, W, 90)]
        parts.append(stroke(pts, col, rng, width=2.6 + i * 0.4, amp=4, over=8, opacity=0.55))

    # 星星与亮点
    stars = [
        (260, 44, 13, "#ffe58c"), (330, 118, 9, "#ffffff"), (520, 48, 11, "#ffd1e0"),
        (590, 166, 12, "#ffe58c"), (700, 198, 9, "#ffffff"), (805, 42, 10, "#a9f0d8"),
        (60, 132, 8, "#ffffff"), (225, 208, 10, "#ffd1e0"), (490, 250, 8, "#ffe58c"),
        (760, 262, 9, "#a9f0d8"), (380, 196, 7, "#ffffff"), (860, 118, 7, "#ffe58c"),
    ]
    for x, y, r, col in stars:
        parts += star(x, y, r, col, rng, ink=(r >= 10))
    for _ in range(46):
        x, y = rng.uniform(12, W - 12), rng.uniform(12, H - 44)
        parts += dot(x, y, rng.uniform(1.4, 3.2), rng.choice(["#ffffff", "#ffe58c", "#a9f0d8"]), rng)

    parts += planet(122, 92, 30, "#ffbe6b", rng, ring_color="#ffe08a")
    parts += planet(772, 78, 34, "#f18fb4", rng, ring_color=None)
    parts += rocket(450, 78, 1.05, rng)

    # 底部「星球地面」：两级歪斜色带 + 环形山，让角色像站在星球上
    ground_back = [(0, 292), (120, 276), (260, 289), (410, 272), (560, 286),
                   (700, 274), (820, 288), (W, 278), (W, H), (0, H)]
    parts.append(f'<path d="{d_of(wobble(ground_back, rng, 4, close=True), True)}" '
                 f'fill="#5b4a9c" opacity="0.9"/>')
    for h in hatch_strokes(ground_back, 6, rng):
        if max(p[1] for p in h) > H - 2:
            continue
        hj = jitter(subdivide(h, 1.2, rng, 0.6), 0.6, rng)
        parts.append(f'<path d="{d_of(hj)}" fill="none" stroke="#8b7ad0" '
                     f'stroke-width="2.6" opacity="0.4"/>')
    ground_front = [(0, 306), (150, 296), (310, 310), (470, 298), (630, 309), (790, 297),
                    (W, 306), (W, H), (0, H)]
    parts.append(f'<path d="{d_of(wobble(ground_front, rng, 3.5, close=True), True)}" '
                 f'fill="#3b3379" opacity="0.95"/>')
    for gx, gy, gr in [(80, 302, 13), (285, 309, 9), (520, 304, 12), (700, 307, 10)]:
        parts += blob(gx, gy, gr, gr * 0.42, "#8d7fd0", rng, hatch=1, opacity=0.5, amp=2.5)

    parts.append('</svg>')
    OUT.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"OK -> {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
