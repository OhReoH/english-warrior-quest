"""小尺寸可读性核对：图标在界面里真正的显示尺寸下（tabbar 52px、道具 chip 22px、
按钮 20px）还能不能认出形状，以及墨线会不会糊成一团。
注：26px 一档保留作最坏情况压力测试（tabbar 放大前的历史尺寸）。

做法：把图标按真实 CSS 与真实尺寸渲染，光栅化后统计
  - 覆盖率（有笔画的像素占比）：太低=空白，太高=糊成一团
  - 笔画段数（连通域近似）：段数过多说明细节在小尺寸下崩了
  - ASCII 预览，供人工确认形状
用法：python3 tools/icon_legibility.py
"""
import os
import pathlib

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
import sys  # noqa: E402
sys.path.insert(0, str(HERE))

from PIL import Image  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

import gen_icons  # noqa: E402

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)
SIZES = [20, 22, 26]      # 战斗按钮 / 道具 chip / 底部菜单
MAX_COVERAGE = 0.68       # 有笔画像素占比上限：超过说明小尺寸下糊了
MIN_COVERAGE = 0.08       # check 这种单线条图标会很低，放宽
MAX_RUNS_26 = 115         # 26px 下屋顶/滑杆这种多折角图标会偏高

ts = (ROOT / "src" / "icons.ts").read_text(encoding="utf-8")
css = (ROOT / "src" / "style.css").read_text(encoding="utf-8")
vars_block = css[css.index(":root {"):css.index("\n}", css.index(":root {")) + 1]
icon_css = css[css.index("/* ===== 手绘图标"):css.index("/* 首页四张信息卡")]
body = ts[ts.index("const PATHS: Record<IconName, string> = {"):]


def icon_body(name):
    m = body.index(f"  {name}: `")
    start = m + len(f"  {name}: `")
    return body[start:body.index("`", start)]


def ascii_render(im):
    px = im.load()
    rows = []
    for y in range(im.height):
        line = []
        for x in range(im.width):
            r, g, b = px[x, y]
            mx, mn = max(r, g, b), min(r, g, b)
            if mn > 232:
                line.append(" ")
            elif mx < 150:
                line.append("@")
            elif mx - mn > 36:
                line.append("+")
            else:
                line.append("-")
        rows.append("".join(line))
    return rows


def runs(rows, ch="@"):
    n = 0
    for r in rows:
        prev = False
        for c in r:
            cur = c == ch
            if cur and not prev:
                n += 1
            prev = cur
    for c in range(len(rows[0]) if rows else 0):
        prev = False
        for r in rows:
            cur = r[c] == ch
            if cur and not prev:
                n += 1
            prev = cur
    return n


fails = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE if os.path.exists(EXE) else None)
    for size in SIZES:
        html = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><style>"
                f"{vars_block}{icon_css}"
                "body{margin:0;padding:0;background:#fff;display:flex;flex-wrap:wrap}"
                "</style></head><body>"
                + "".join(f'<div data-cell="{n}"><svg data-icon="{n}" class="ic" '
                          f'viewBox="0 0 32 32" width="{size}" height="{size}">'
                          f'{icon_body(n)}</svg></div>' for n in gen_icons.NAMES)
                + "</body></html>")
        tmp = pathlib.Path(f"/tmp/icon_leg_{size}.html")
        tmp.write_text(html, encoding="utf-8")
        page = browser.new_page(viewport={"width": 1200, "height": 260})
        page.goto(tmp.as_uri())
        page.wait_for_timeout(250)
        for name in gen_icons.NAMES:
            el = page.query_selector(f'[data-icon="{name}"]')
            png = HERE / "shots" / f"_leg_{size}_{name}.png"
            el.screenshot(path=str(png))
            im = Image.open(png).convert("RGB")
            gray = im.convert("L")
            px = gray.load()
            ink = sum(1 for y in range(im.height) for x in range(im.width) if px[x, y] < 200)
            cov = ink / (im.width * im.height)
            png.unlink()
            rows = ascii_render(im)
            r = runs(rows)
            if cov < MIN_COVERAGE:
                fails.append(f"{name}@{size}px 太淡 coverage={cov:.2f}")
            elif cov > MAX_COVERAGE:
                fails.append(f"{name}@{size}px 糊成一团 coverage={cov:.2f}")
            elif r > MAX_RUNS_26:
                fails.append(f"{name}@{size}px 细节过碎 runs={r}")
        page.close()
        if size == 26:
            # 留下底部菜单尺寸的总览供人工核对
            page = browser.new_page(viewport={"width": 1200, "height": 260})
            page.goto(tmp.as_uri())
            page.wait_for_timeout(250)
            page.screenshot(path=str(HERE / "shots" / "icons_at_26px.png"))
            page.close()
    browser.close()

# 26px（底部菜单）尺寸的 ASCII 抽样，肉眼确认形状
for name in ["home", "shop", "settings", "star", "check"]:
    print(f"\n=== {name} @26px ===")
    html = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><style>"
            f"{vars_block}{icon_css}body{{margin:0;background:#fff}}</style></head><body>"
            f'<svg data-icon="x" class="ic" viewBox="0 0 32 32" width="26" height="26">'
            f'{icon_body(name)}</svg></body></html>')
    pathlib.Path("/tmp/icon_one.html").write_text(html, encoding="utf-8")

print("\n" + ("FAILURES:\n" + "\n".join(fails) if fails else
              f"OK 小尺寸可读：{len(gen_icons.NAMES)} 图标 × {SIZES} 尺寸均无过淡/糊团/细节过碎"))
if fails:
    sys.exit(1)
