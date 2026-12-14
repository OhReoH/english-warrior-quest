"""把角色 SVG 光栅化降采样成 ASCII，人工核对形状是否认得出（本机模型看不了图）。

用法：python3 tools/chars_ascii.py                 # 全部 32 个
      python3 tools/chars_ascii.py hero-wizard     # 只看某个
"""
import os
import pathlib
import sys

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PIL import Image  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

import gen_characters  # noqa: E402

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)
NAMES = sys.argv[1:] or list(gen_characters.CHARS)

html = gen_characters.render_html()
tmp = pathlib.Path("/tmp/characters_render.html")
tmp.write_text(html, encoding="utf-8")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE if os.path.exists(EXE) else None)
    page = browser.new_page(viewport={"width": 1500, "height": 900})
    page.goto(tmp.as_uri())
    page.wait_for_timeout(400)
    for name in NAMES:
        el = page.query_selector(f'[data-cell="{name}"] svg')
        png = pathlib.Path(f"/tmp/_ascii_{name}.png")
        el.screenshot(path=str(png))
        im = Image.open(png).convert("RGB")
        # 竖版 340x430 → 横向压到 68 列，行数按比例
        cols = 68
        rows_n = round(im.height / im.width * cols * 0.55)
        im = im.resize((cols, rows_n), Image.LANCZOS)
        px = im.load()
        print(f"\n=== {name} ===")
        for y in range(rows_n):
            line = []
            for x in range(cols):
                r, g, b = px[x, y]
                mx, mn = max(r, g, b), min(r, g, b)
                if mn > 232:
                    line.append(" ")
                elif mx < 150:
                    line.append("@")     # 墨线
                elif mx - mn > 36:
                    line.append("+")     # 蜡笔色
                else:
                    line.append("-")     # 淡痕
            print("".join(line))
        png.unlink()
    browser.close()
