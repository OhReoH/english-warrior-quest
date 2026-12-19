#!/usr/bin/env python3
"""生成单个勇士 vs 单个怪兽的对峙对比图（工作区根目录 showdown_1v1.png）。

直接内嵌蜡笔宇宙 SVG 与两张角色 PNG，用真实 CSS 滤镜渲染，
与首页展示区保持一致，不依赖本地预览服务。

用法：python3 tools/showdown_1v1.py
"""
import base64
import os
import pathlib

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
from playwright.sync_api import sync_playwright  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
WEB = HERE.parent
OUT = WEB.parent / "showdown_1v1.png"
BG = WEB / "public" / "backgrounds" / "showdown-space.svg"
HERO = WEB / "public" / "characters" / "hero-wizard.png"
MONSTER = WEB / "public" / "characters" / "monster-letter.png"
EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)


def data_uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


GLOW = """
filter:
  drop-shadow(0 0 2px #fff) drop-shadow(0 0 4px #fff)
  drop-shadow(0 0 6px #fff) drop-shadow(0 0 9px rgba(255,255,255,.95))
  drop-shadow(0 0 13px rgba(28,24,74,.7))
  drop-shadow(0 6px 10px rgba(12,10,40,.4));
"""

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}
body{{margin:0;width:1080px;height:520px;background:#fff8ec;
  font-family:"PingFang SC","Microsoft YaHei",sans-serif}}
h1{{margin:0;height:78px;display:grid;place-items:center;color:#4f4c2e;
  font-size:30px;letter-spacing:1px}}
.panel{{position:relative;width:1000px;height:390px;margin:0 auto;
  border-radius:22px;overflow:hidden;box-shadow:0 12px 28px rgba(40,30,90,.22);
  background-image:url('{data_uri(BG, "image/svg+xml")}');
  background-size:cover;background-position:center;display:flex;align-items:flex-end}}
.side{{position:relative;flex:1;height:100%}}
img{{position:absolute;bottom:8px;height:300px;width:auto;max-width:100%;
  object-fit:contain;{GLOW}}}
.hero{{left:24%}}
.monster{{right:24%}}
</style></head><body>
<h1>单个勇士 vs 单个怪兽（首页对峙展示区 · 蜡笔宇宙背景）</h1>
<div class="panel">
  <div class="side"><img class="hero" src="{data_uri(HERO, "image/png")}"></div>
  <div class="side"><img class="monster" src="{data_uri(MONSTER, "image/png")}"></div>
</div>
</body></html>"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE, headless=True)
    page = browser.new_page(viewport={"width": 1080, "height": 520}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_function("Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)")
    page.screenshot(path=str(OUT), full_page=True)
    browser.close()
print(f"OK -> {OUT} ({OUT.stat().st_size} bytes)")
