#!/usr/bin/env python3
"""把 tools/gen_characters.py 生成的 SVG 光栅化成 public/characters/*.png。

透明底、按内容裁切 + 2px 余量（与 character-images.ts 的 bbox 逻辑匹配），
最高 640px 立绘、全角色统一缩放基准。

用法：python3 tools/gen_characters_png.py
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

OUT = HERE.parent / "public" / "characters"
OUT.mkdir(parents=True, exist_ok=True)
MAX_SIDE = 640
EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

html = gen_characters.render_html()
tmp = pathlib.Path("/tmp/characters_render.html")
tmp.write_text(html, encoding="utf-8")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE if os.path.exists(EXE) else None)
    page = browser.new_page(viewport={"width": 1500, "height": 900})
    page.goto(tmp.as_uri())
    page.wait_for_timeout(400)
    for name in gen_characters.CHARS:
        el = page.query_selector(f'[data-cell="{name}"] svg')
        png = pathlib.Path(f"/tmp/_char_{name}.png")
        # omit_background=True：背景透明，否则白页面底色会被合成进 PNG（四角白底 bug）
        el.screenshot(path=str(png), omit_background=True)
        im = Image.open(png).convert("RGBA")
        box = im.getbbox()
        if box:
            pad = 2
            box = (max(0, box[0] - pad), max(0, box[1] - pad),
                   min(im.width, box[2] + pad), min(im.height, box[3] + pad))
            im = im.crop(box)
        if max(im.size) > MAX_SIDE:
            k = MAX_SIDE / max(im.size)
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        target = OUT / f"{name}.png"
        im.save(target, optimize=True)
        print(f"{name}.png {im.size[0]}x{im.height} {target.stat().st_size // 1024}KB")
        png.unlink()
    browser.close()
print("OK ->", OUT)
