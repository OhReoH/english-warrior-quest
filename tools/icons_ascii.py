"""把图标光栅化后降采样成 ASCII，供无视觉模型时人工核对「形状是否还认得出」+「够不够粗糙」。

自建页面（viewBox 外扩 4 格，出头的续笔不会被裁掉），不依赖 gallery 页。
用法：python3 tools/icons_ascii.py            # 全部 22 个
      python3 tools/icons_ascii.py sword star  # 只看某几个
"""
import os
import re
import sys
import pathlib

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from PIL import Image  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

import gen_icons  # noqa: E402

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)
NAMES = sys.argv[1:] or gen_icons.NAMES
SCALE = int(os.environ.get("ASCII_SCALE", "3"))
PAD = 4                      # viewBox 外扩，容纳出头笔画
SIDE = (32 + 2 * PAD) * SCALE

ts = (ROOT / "src" / "icons.ts").read_text(encoding="utf-8")
css = (ROOT / "src" / "style.css").read_text(encoding="utf-8")
vars_block = css[css.index(":root {"):css.index("\n}", css.index(":root {")) + 1]
icon_css = css[css.index("/* ===== 手绘图标"):css.index("/* 首页四张信息卡")]
body = ts[ts.index("const PATHS: Record<IconName, string> = {"):]


def icon_body(name):
    m = body.index(f"  {name}: `")
    start = m + len(f"  {name}: `")
    end = body.index("`", start)
    return body[start:end]


html = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><style>"
        f"{vars_block}{icon_css}"
        "body{margin:0;padding:0;background:#fff;display:flex;flex-wrap:wrap}"
        "svg{margin:0}"
        "</style></head><body>"
        + "".join(f'<div data-cell="{n}"><svg data-icon="{n}" class="ic" '
                  f'viewBox="{-PAD} {-PAD} {32 + 2 * PAD} {32 + 2 * PAD}" '
                  f'width="{(32 + 2 * PAD) * SCALE}" height="{(32 + 2 * PAD) * SCALE}">'
                  f'{icon_body(n)}</svg></div>' for n in NAMES)
        + "</body></html>")
page_path = pathlib.Path("/tmp/icon_ascii.html")
page_path.write_text(html, encoding="utf-8")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE if os.path.exists(EXE) else None)
    pg = browser.new_page(viewport={"width": 1400, "height": 400})
    pg.goto(page_path.as_uri())
    pg.wait_for_timeout(300)
    rows_map = {}
    for name in NAMES:
        el = pg.query_selector(f'[data-icon="{name}"]')
        if el is None:
            print("missing", name)
            continue
        png = HERE / "shots" / f"_ascii_{name}.png"
        el.screenshot(path=str(png))
        im = Image.open(png).convert("RGB")
        if im.size != (SIDE, SIDE):
            im = im.resize((SIDE, SIDE), Image.LANCZOS)
        px = im.load()
        rows = []
        for y in range(SIDE):
            line = []
            for x in range(SIDE):
                r, g, b = px[x, y]
                mx, mn = max(r, g, b), min(r, g, b)
                if mn > 232:
                    line.append(" ")
                elif mx < 150:
                    line.append("@")      # 墨线
                elif mx - mn > 36:
                    line.append("+")      # 蜡笔色块
                else:
                    line.append("-")      # 淡痕 / ghost / 浅灰
            rows.append("".join(line))
        rows_map[name] = rows
        png.unlink()
    browser.close()

for name in NAMES:
    rows = rows_map[name]
    ink = sum(r.count("@") for r in rows)
    wax = sum(r.count("+") for r in rows)
    runs = 0
    for r in rows:
        prev = False
        for ch in r:
            cur = ch == "@"
            if cur and not prev:
                runs += 1
            prev = cur
    print(f"\n=== {name}  ink={ink} wax={wax} ink_runs={runs} ===")
    for r in rows:
        print(r)
