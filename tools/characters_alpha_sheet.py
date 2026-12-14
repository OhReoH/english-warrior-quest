#!/usr/bin/env python3
"""32 角色透明底验收图：把 PNG 摆在深色棋盘上，肉眼即可看出是否还残留白底方块。

同时输出机器判定：每张图四角 alpha、四边不透明占比、以及「整张图里纯白像素占比」
（蜡笔风角色不该有大片纯白，纯白占比高说明底色没抠干净）。

用法：python3 tools/characters_alpha_sheet.py
输出：tools/shots/characters_alpha_sheet.png
"""
import pathlib

from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "public" / "characters"
OUT = HERE.parent / "tools" / "shots" / "characters_alpha_sheet.png"

CELL_W, CELL_H, PAD = 150, 170, 8
COLS = 8
A = (38, 44, 58)      # 深色格
B = (54, 62, 78)      # 棋盘另一色

files = sorted(p for p in SRC.glob("*.png"))
rows = (len(files) + COLS - 1) // COLS
canvas = Image.new("RGB", (COLS * CELL_W, rows * CELL_H), A)
draw = ImageDraw.Draw(canvas)

problems = []
for idx, p in enumerate(files):
    r, c = divmod(idx, COLS)
    x0, y0 = c * CELL_W, r * CELL_H
    for gx in range(0, CELL_W, 16):
        for gy in range(0, CELL_H, 16):
            if ((gx // 16) + (gy // 16)) % 2:
                draw.rectangle([x0 + gx, y0 + gy, x0 + gx + 15, y0 + gy + 15], fill=B)
    im = Image.open(p).convert("RGBA")
    k = min((CELL_W - 2 * PAD) / im.width, (CELL_H - 2 * PAD - 12) / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    px = im.load()
    corners = [px[0, 0][3], px[im.width - 1, 0][3], px[0, im.height - 1][3], px[im.width - 1, im.height - 1][3]]
    edge = sum(1 for xx in range(im.width) if px[xx, 0][3] > 16 or px[xx, im.height - 1][3] > 16)
    edge += sum(1 for yy in range(im.height) if px[0, yy][3] > 16 or px[im.width - 1, yy][3] > 16)
    edge_pct = edge / (2 * im.width + 2 * im.height) * 100
    pure_white = sum(1 for v in im.getdata() if v[3] > 200 and v[0] > 248 and v[1] > 248 and v[2] > 248)
    white_pct = pure_white / (im.width * im.height) * 100
    if max(corners) > 16 or edge_pct >= 60 or white_pct > 12:
        problems.append(f"{p.name}: corners={corners} edge={edge_pct:.0f}% white={white_pct:.1f}%")
    paste_x = x0 + (CELL_W - im.width) // 2
    paste_y = y0 + (CELL_H - im.height) // 2
    canvas.paste(im, (paste_x, paste_y), im)

OUT.parent.mkdir(parents=True, exist_ok=True)
canvas.save(OUT, optimize=True)
print(f"{len(files)} characters -> {OUT}")
print("PROBLEMS:", problems if problems else "none")
