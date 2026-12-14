"""生成手绘图标总览图（含底部菜单实际效果），供人工核对风格是否统一。

做法：直接复用 src/style.css 里的图标 CSS 与 tabbar CSS，把 src/icons.ts 的图标
按真实类名渲染，再用本机 Playwright（开源、免费）光栅化成 PNG。
用法：python3 tools/icon_sheet.py
"""
import os
import re
import pathlib

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
ICONS = (ROOT / "src" / "icons.ts").read_text(encoding="utf-8")
CSS = (ROOT / "src" / "style.css").read_text(encoding="utf-8")

names = re.findall(r"'([a-z]+)'", re.search(r"export type IconName =\n(.*?);", ICONS, re.S).group(1))
body = re.search(r"const PATHS: Record<IconName, string> = \{(.*?)\n\};", ICONS, re.S).group(1)
icons = {m.group(1): m.group(2) for m in re.finditer(r"\n  ([a-z]+): `(.*?)`,?", body, re.S)}
missing = set(names) - set(icons)
if missing:
    raise SystemExit(f"图标缺实现：{sorted(missing)}")

LABEL = {
    "profile": "用户信息", "shop": "商店", "home": "主页", "ranking": "排行榜", "settings": "设置",
    "book": "阅读", "sword": "开始冒险 / 出题", "magnifier": "智慧放大镜", "shield": "守护盾牌",
    "bolt": "双倍能量", "potion": "活力药水", "bubble": "翻译精灵", "speaker": "音效 / 听力题",
    "vibrate": "受击震动", "clock": "时长提醒", "cube": "画面模式", "trash": "重置进度",
    "chart": "我的成绩", "back": "返回", "check": "使用中", "lock": "未解锁", "star": "下一关",
}

vars_block = re.search(r":root \{(.*?)\n\}", CSS, re.S).group(1)
icon_css = CSS[CSS.index("/* ===== 手绘图标"):CSS.index("/* 首页四张信息卡")]
# 底部菜单样式：从 .tabbar 起，到最后一个 .tabbar-* 规则止（不能漏 .tabbar-icon，否则核对无意义）
tab_start = CSS.index(".tabbar {")
last_tab = max(CSS.index(sel) for sel in [".tabbar-icon .ic {", ".tabbar-item.active .tabbar-icon .ic {"])
tab_end = CSS.index("}", CSS.index("}", last_tab) + 1) + 1
tab_css = CSS[tab_start:tab_end]
if ".tabbar-icon .ic" not in tab_css or ".tabbar-item.active" not in tab_css:
    raise SystemExit("没抓到底部菜单的图标配色规则，核对脚本需更新")

cards = "".join(
    '<figure><div class="box">'
    f'<svg class="ic" viewBox="0 0 32 32" width="64" height="64">{icons[n]}</svg>'
    '</div>'
    f'<figcaption>{LABEL.get(n, n)}</figcaption></figure>'
    for n in names
)
tabbar = (
    '<nav class="tabbar">'
    + "".join(
        f'<button class="tabbar-item{" active" if k == "home" else ""}"><span class="tabbar-icon">'
        f"<svg class=\"ic\" viewBox=\"0 0 32 32\" width=\"26\" height=\"26\">{icons[k]}</svg></span></button>"
        for k in ["profile", "shop", "home", "ranking", "settings"]
    )
    + "</nav>"
)
chips = '<div class="row">' + "".join(
    f'<span class="chip"><svg class="ic" viewBox="0 0 32 32" width="22" height="22">{icons[k]}</svg>{LABEL[k]}</span>'
    for k in ["magnifier", "shield", "bolt", "potion", "bubble"]
) + "</div>"

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
:root {{{vars_block}}}
{icon_css}
{tab_css}
body {{ margin:0; padding:30px; background:#f4f8fd; color:#1d2b3a; font-family:-apple-system,"PingFang SC",sans-serif; }}
h1 {{ font-size:20px; margin:0 0 4px; }} h2 {{ font-size:15px; margin:26px 0 10px; }}
p.sub {{ color:#637587; font-size:13px; margin:0; }}
main {{ display:grid; grid-template-columns:repeat(6,1fr); gap:12px; margin-top:16px; }}
figure {{ margin:0; padding:12px 8px 10px; border:1px solid #dbe6f2; border-radius:14px; background:#fff; text-align:center; }}
.box {{ display:flex; align-items:center; justify-content:center; height:72px; }}
figcaption {{ font-size:12px; color:#637587; }}
.tabbar {{ position:static; border-radius:16px; box-shadow:0 6px 20px rgba(59,125,221,.10); }}
.row {{ display:flex; gap:10px; flex-wrap:wrap; }}
.chip {{ display:flex; align-items:center; gap:6px; padding:8px 12px; background:#fff; border:1px solid #dbe6f2; border-left:4px solid #5b8ff9; border-radius:10px; font-size:13px; }}
</style></head><body>
<h1>手绘图标集 · 共 {len(names)} 个</h1>
<p class="sub">墨线 #4f4c2e；蜡笔色块 赭黄 #d79a55 / 芥黄 #f2cf83 / 薄荷 #8ad4bc / 米白 #fdf8e9（取自参考手绘素材的主色）</p>
<main>{cards}</main>
<h2>底部菜单实际效果（左起：用户信息 / 商店 / 主页·激活 / 排行榜 / 设置）</h2>
{tabbar}
<h2>战斗道具栏</h2>
{chips}
</body></html>"""
out_html = HERE / "shots" / "icon_sheet.html"
out_png = HERE / "shots" / "handdrawn_icons.png"
out_html.write_text(html, encoding="utf-8")

from playwright.sync_api import sync_playwright

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE if os.path.exists(EXE) else None)
    page = browser.new_page(viewport={"width": 1000, "height": 900}, device_scale_factor=2)
    page.goto(out_html.as_uri())
    page.wait_for_timeout(400)

    # 客观核对：每个图标都画出了墨线，且至少一个蜡笔色块生效；
    # 底部菜单的激活项必须比未激活项更"上色"。
    audit = page.evaluate("""() => {
      const near = (a, b, t) => Math.abs(a[0]-b[0]) <= t && Math.abs(a[1]-b[1]) <= t && Math.abs(a[2]-b[2]) <= t;
      const stats = (svg) => {
        const line = svg.querySelector('.ic-line');
        const fill = svg.querySelector('.ic-fill');
        const cs = line ? getComputedStyle(line) : null;
        const cf = fill ? getComputedStyle(fill) : null;
        const boxes = [...svg.querySelectorAll('path')].map((el) => { try { const bb = el.getBBox(); return bb.width * bb.height; } catch { return 0; } });
        return {
          ink: cs ? cs.stroke : null,
          fill: cf ? cf.fill : null,
          hatch: [...svg.querySelectorAll('.ic-hatch')].map(h => getComputedStyle(h).stroke),
          widths: [...svg.querySelectorAll('.ic-line')].map(l => getComputedStyle(l).strokeWidth),
          smooth: [...svg.querySelectorAll('path')].filter(p => /[CcSsQqAa]/.test(p.getAttribute('d') || '')).length,
          area: boxes.reduce((a, b) => a + b, 0),
          opacity: getComputedStyle(svg).opacity,
        };
      };
      const gallery = [...document.querySelectorAll('main figure svg.ic')].map(stats);
      const tabs = [...document.querySelectorAll('.tabbar-item')].map((b) => ({ active: b.classList.contains('active'), ...stats(b.querySelector('svg.ic')) }));
      return { gallery, tabs };
    }""")

    def to_rgb(value):
        m = re.search(r"rgb\((\d+), (\d+), (\d+)\)", value or "")
        return tuple(int(v) for v in m.groups()) if m else None

    palette = [(215, 154, 85), (242, 207, 131), (138, 212, 188), (253, 248, 233)]
    hatch_palette = [(176, 118, 60), (215, 154, 85), (95, 174, 149)]
    bad_ink = [i for i, g in enumerate(audit["gallery"]) if to_rgb(g["ink"]) != (79, 76, 46)]
    # back / check 是纯线条图标，本来就没有色块，属于预期
    bad_fill = [i for i, g in enumerate(audit["gallery"]) if g["fill"] and to_rgb(g["fill"]) not in palette]
    blank = [i for i, g in enumerate(audit["gallery"]) if g["area"] < 60]
    # 粗糙度：不允许贝塞尔/圆弧；有色块的图标必须有蜡笔Scratch痕，且痕色比色块深一档
    smooth = [i for i, g in enumerate(audit["gallery"]) if g["smooth"]]
    no_hatch = [i for i, g in enumerate(audit["gallery"]) if g["fill"] and not g["hatch"]]
    bad_hatch = [i for i, g in enumerate(audit["gallery"])
                 if any(to_rgb(h) not in hatch_palette for h in g["hatch"])]
    uniform_w = [i for i, g in enumerate(audit["gallery"]) if len(g["widths"]) >= 3 and len(set(g["widths"])) < 2]
    active = [t for t in audit["tabs"] if t["active"]]
    idle = [t for t in audit["tabs"] if not t["active"]]
    if bad_ink or bad_fill or blank:
        raise SystemExit(f"图标渲染异常 ink越界={bad_ink} 色块异常={bad_fill} 面积过小={blank}")
    if smooth or no_hatch or bad_hatch:
        raise SystemExit(f"手绘特征缺失/退化：含平滑曲线={smooth} 无色块Scratch痕={no_hatch} 痕色异常={bad_hatch}")
    if uniform_w:
        raise SystemExit(f"这些图标线宽完全一致，笔压没有变化：{uniform_w}")
    if not active or to_rgb(active[0]["ink"]) != (79, 76, 46) or to_rgb(idle[0]["ink"]) == to_rgb(active[0]["ink"]):
        raise SystemExit("底部菜单激活态与未激活态没有区分")
    page.screenshot(path=str(out_png), full_page=True)
    browser.close()
    hatch_total = sum(len(g["hatch"]) for g in audit["gallery"])
    print(f"核对通过：{len(audit['gallery'])} 个图标全为抖动的直线段（无贝塞尔/圆弧）；"
          f"蜡笔Scratch痕共 {hatch_total} 条且比色块深一档；"
          f"激活态 {active[0]['ink']} vs 未激活 {idle[0]['ink']}")
print("OK ->", out_png, os.path.getsize(out_png), "bytes;", len(names), "icons")
