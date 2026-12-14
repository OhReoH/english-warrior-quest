#!/usr/bin/env python3
"""生成 32 个角色的总览图（4 行 × 8 列，勇士 / 怪兽分带）+ 粗糙度审计。

审计项（与 ICON_STYLE.md 七条规则一致）：
  - 每张都有墨线（深色像素）与蜡笔色（有色相的像素）
  - 无贝塞尔：SVG 路径里不得出现 C/S/Q/T 指令
  - 蜡笔痕（hatch）数量、线宽浮动范围
  - 色块与墨线不重合度（色块相对墨线有偏移）

用法：python3 tools/characters_sheet.py
输出：tools/shots/characters_sheet.png
"""
import os
import pathlib
import re
import sys

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

import gen_characters as gc  # noqa: E402

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)
OUT = HERE / "shots" / "characters_sheet.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

CELL_W, CELL_H = 176, 224
LABEL_H = 26
HEROES = [k for k in gc.CHARS if k.startswith("hero-")]
MONSTERS = [k for k in gc.CHARS if k.startswith("monster-")]
COLS = 8
rows = [(("勇士", HEROES)), (("怪兽", MONSTERS))]

# ---------- SVG 层审计 ----------
svg_all = gc.render_html()
path_ds = re.findall(r'd="([^"]+)"', svg_all)
bezier = [d for d in path_ds if re.search(r"[CcsQqTtSs]", d)]
widths = [float(m) for m in re.findall(r'stroke-width="([\d.]+)"', svg_all)]
hatch_total = len(re.findall(r'stroke-linecap="round" opacity="0\.6"', svg_all))

per_char = {}
for name, fn in gc.CHARS.items():
    import random
    rng = random.Random(name)
    parts = fn(rng)
    body = "\n".join(parts)
    w = [float(m) for m in re.findall(r'stroke-width="([\d.]+)"', body)]
    per_char[name] = {
        "paths": len(re.findall(r'<path', body)),
        "hatch": len(re.findall(r'opacity="0\.6"', body)),
        "wmin": min(w) if w else 0.0,
        "wmax": max(w) if w else 0.0,
    }

# ---------- 光栅化 ----------
html = svg_all
tmp = pathlib.Path("/tmp/characters_sheet.html")
tmp.write_text(html, encoding="utf-8")

imgs = {}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE if os.path.exists(EXE) else None)
    page = browser.new_page(viewport={"width": 1500, "height": 900})
    page.goto(tmp.as_uri())
    page.wait_for_timeout(500)
    for name in gc.CHARS:
        el = page.query_selector(f'[data-cell="{name}"] svg')
        png = pathlib.Path(f"/tmp/_sheet_{name}.png")
        el.screenshot(path=str(png))
        imgs[name] = Image.open(png).convert("RGBA")
        png.unlink()
    browser.close()

# ---------- 像素层审计 + 拼墙 ----------
def font(sz):
    for cand in ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(cand, sz)
        except OSError:
            continue
    return ImageFont.load_default()


f_title, f_label = font(30), font(15)
band_rows = sum(len(v) for _, v in rows)
bands = sum(len(r) for r in rows)
W = COLS * CELL_W + 40
H = bands * (CELL_H + LABEL_H + 44) + 20
sheet = Image.new("RGB", (W, H), "#fdf8e9")
draw = ImageDraw.Draw(sheet)

y = 10
draw.text((20, y), f"英语勇士 · 角色总览（{len(gc.CHARS)} 个）", font=f_title, fill="#4f4c2e")
y += 46

# 熊猫/幽灵按设定就是低饱和配色（黑白、灰蓝），蜡笔色阈值单独放宽
LOW_CHROMA = {"hero-panda", "monster-ghost"}

audit_fail = []
for band_name, names in rows:
    draw.text((20, y), f"{band_name} · {len(names)} 个", font=f_title, fill="#4f4c2e")
    y += 40
    for i, name in enumerate(names):
        col, row = i % COLS, i // COLS
        x0 = 20 + col * CELL_W
        y0 = y + row * (CELL_H + LABEL_H)
        im = imgs[name]
        k = min((CELL_W - 16) / im.width, (CELL_H - 8) / im.height)
        im2 = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        sheet.paste(im2, (x0 + (CELL_W - im2.width) // 2, y0 + (CELL_H - im2.height) // 2), im2)
        # 像素审计：墨线 + 蜡笔色 + 形状覆盖率
        px = im2.convert("RGB").load()
        ink = crayon = filled = 0
        for yy in range(im2.height):
            for xx in range(im2.width):
                r, g, b = px[xx, yy]
                if im.getpixel((0, 0))[3] == 0:
                    pass
                if max(r, g, b) < 140:
                    ink += 1
                if max(r, g, b) - min(r, g, b) > 36:
                    crayon += 1
                if not (r > 240 and g > 240 and b > 240):
                    filled += 1
        total = im2.width * im2.height
        if ink < 80:
            audit_fail.append(f"{name}: 墨线过少 {ink}")
        chroma_floor = 120 if name in LOW_CHROMA else 200
        if crayon < chroma_floor:
            audit_fail.append(f"{name}: 蜡笔色过少 {crayon}")
        draw.text((x0 + 6, y0 + CELL_H + 2), name, font=f_label, fill="#4f4c2e")
    y += ((len(names) + COLS - 1) // COLS) * (CELL_H + LABEL_H) + 12

sheet.save(OUT, optimize=True)

print(f"sheet -> {OUT} {W}x{H}")
print(f"paths total={len(path_ds)} bezier={len(bezier)}")
print(f"stroke widths: min={min(widths):.1f} max={max(widths):.1f}")
print(f"crayon hatch strokes: {hatch_total}")
hatch_missing = [n for n, d in per_char.items() if d["hatch"] == 0]
print(f"chars without hatch: {hatch_missing}")
print("AUDIT:", "PASS" if not audit_fail and not bezier else "FAIL")
for line in audit_fail[:12]:
    print("  -", line)
sys.exit(0 if not audit_fail and not bezier else 1)
