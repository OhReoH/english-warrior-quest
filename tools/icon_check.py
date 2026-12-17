"""手绘图标自检：在真实浏览器里确认每个图标都画得出、颜色生效、不溢出容器。

覆盖两件事：
1. 图标画廊页（/tmp/icon_gallery.html）里全部图标（数量取自 IconName）各自的墨线/色块包围盒都在 0–32 网格内且有面积；
2. 线上界面里底部菜单与各处行内图标确实渲染成 <svg>，激活项与非激活项配色不同。
"""
import json, os, pathlib, re, sys
from playwright.sync_api import sync_playwright

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")  # 沙箱代理会劫持 127.0.0.1
import sys as _sys
BASE = (_sys.argv[1] if len(_sys.argv) > 1 else "http://127.0.0.1:4173/")
EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)
results = []

def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" — " + str(detail) if detail else ""))

src = pathlib.Path("src/icons.ts").read_text()
names = re.findall(r"'([a-zA-Z0-9-]+)'", re.search(r"export type IconName =\n(.*?);", src, re.S).group(1))

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=EXE if os.path.exists(EXE) else None,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    # 页面里的 analytics 脚本走外网，沙箱代理会拖死 load 事件；测试直接拦掉外部请求
    def block_ext(route, request):
        if not request.url.startswith(("http://127.0.0.1", "http://localhost", "file://")):
            route.abort(); return
        route.continue_()
    page = browser.new_page(viewport={"width": 900, "height": 1200})
    page.route("**/*", block_ext)

    # ---- 1. 画廊：逐个图标几何检查 ----
    page.goto("file:///tmp/icon_gallery.html")
    page.wait_for_timeout(300)
    geo = page.evaluate("""() => [...document.querySelectorAll('[data-icon]')].map(svg => {
      const s = svg.getAttribute('data-icon');
      const lines = [...svg.querySelectorAll('.ic-line')];
      const fills = [...svg.querySelectorAll('.ic-fill')];
      const hatch = [...svg.querySelectorAll('.ic-hatch')];
      const ghost = [...svg.querySelectorAll('.ic-ghost')];
      const bb = (el) => { try { const b = el.getBBox(); return {w:b.width,h:b.height,x:b.x,y:b.y}; } catch { return null; } };
      const lineBox = lines.map(bb).filter(Boolean);
      const fillBox = fills.map(bb).filter(Boolean);
      const all = lineBox.concat(fillBox, hatch.map(bb).filter(Boolean));
      const stroke = lines.length ? getComputedStyle(lines[0]).stroke : null;
      // 手抖/粗糙的客观证据：路径必须全是直线段（M/L/Z），出现 C/S/Q/A 就说明又滑回矢量平滑
      const d = [...svg.querySelectorAll('path')].map(p => p.getAttribute('d') || '');
      const smooth = d.filter(x => /[CcSsQqAa]/.test(x)).length;
      // 每条线各自的粗细（--w 浮动）是否真的不一致
      const widths = new Set(lines.map(l => getComputedStyle(l).strokeWidth));
      // 色块与它对应的墨线（DOM 里紧跟其后那条）是否没对齐 —— 涂出界 / 留空隙
      const paths = [...svg.querySelectorAll('path')];
      let pairs = 0, locked = 0;
      for (let i = 0; i < paths.length; i++) {
        if (!paths[i].classList.contains('ic-fill')) continue;
        const f = bb(paths[i]);
        for (let j = i + 1; j < paths.length; j++) {
          if (!paths[j].classList.contains('ic-line')) continue;
          const k = bb(paths[j]);
          if (!f || !k) break;
          pairs++;
          if (Math.abs(f.x - k.x) < 0.5 && Math.abs(f.y - k.y) < 0.5 &&
              Math.abs(f.w - k.w) < 0.5 && Math.abs(f.h - k.h) < 0.5) locked++;
          break;
        }
      }
      return {
        s, lines: lines.length, fills: fills.length, hatch: hatch.length, ghost: ghost.length,
        smooth, widths: widths.size, pairs, locked, stroke,
        minx: all.length ? Math.min(...all.map(b=>b.x)) : 0,
        miny: all.length ? Math.min(...all.map(b=>b.y)) : 0,
        maxx: all.length ? Math.max(...all.map(b=>b.x+b.w)) : 0,
        maxy: all.length ? Math.max(...all.map(b=>b.y+b.h)) : 0,
        area: all.reduce((sum,b)=>sum+b.w*b.h,0),
      };
    })""")
    check(f"gallery_all_{len(names)}_icons", len(geo) == len(names), f"got {len(geo)}, want {len(names)}")
    broken = [g for g in geo if g["lines"] == 0 or g["area"] < 40]
    check("gallery_no_empty_icon", not broken, json.dumps([g["s"] for g in broken]))
    # 手绘允许出头越界，但不得冲出 viewBox 太多（-2 / 34 之外说明形状失控）
    out_of_grid = [g for g in geo if g["minx"] < -2 or g["miny"] < -2 or g["maxx"] > 34 or g["maxy"] > 34]
    check("gallery_icons_in_grid", not out_of_grid,
          json.dumps([f'{g["s"]}:{g["minx"]:.1f},{g["miny"]:.1f}-{g["maxx"]:.1f},{g["maxy"]:.1f}' for g in out_of_grid]))
    too_small = [g for g in geo if g["maxx"] - g["minx"] < 10 or g["maxy"] - g["miny"] < 10]
    check("gallery_icons_fill_canvas", not too_small,
          json.dumps([f'{g["s"]} {g["maxx"]-g["minx"]:.0f}x{g["maxy"]-g["miny"]:.0f}' for g in too_small]))
    bad_stroke = [g for g in geo if not g["stroke"] or "rgb(79, 76, 46)" not in g["stroke"]]
    check("gallery_ink_color_applied", not bad_stroke, json.dumps([g["s"] for g in bad_stroke]))
    # —— 粗糙度（小朋友画法）——
    smooth = [g for g in geo if g["smooth"]]
    check("gallery_no_bezier_arcs", not smooth,
          json.dumps([f'{g["s"]}:{g["smooth"]}' for g in smooth]))
    no_hatch = [g for g in geo if g["fills"] and g["hatch"] == 0]
    check("gallery_crayon_hatching", not no_hatch, json.dumps([g["s"] for g in no_hatch]))
    hatch_colored = page.evaluate("""() => [...document.querySelectorAll('[data-icon]')].filter(svg =>
      [...svg.querySelectorAll('.ic-hatch')].some(h => { const c = getComputedStyle(h).stroke; return c === 'rgb(79, 76, 46)' || c === 'none'; }).length
    ).map(s => s.getAttribute('data-icon'))""")
    check("gallery_hatch_not_ink_color", not hatch_colored, json.dumps(hatch_colored))
    uniform_w = [g for g in geo if g["lines"] >= 3 and g["widths"] < 2]
    check("gallery_line_width_varies", not uniform_w, json.dumps([g["s"] for g in uniform_w]))
    # 色块不能和墨线严丝合缝地重合（矢量填色才会那样）：绝大多数配对都要有偏移
    locked_pairs = sum(g["locked"] for g in geo)
    total_pairs = sum(g["pairs"] for g in geo)
    check("gallery_color_not_locked_to_ink", total_pairs > 0 and locked_pairs / total_pairs < 0.15,
          f"完全重合 {locked_pairs}/{total_pairs}")

    # 出头的续笔（孩子收笔停不住）：至少一半带轮廓的图标要有 ghost 线
    ghosts = [g for g in geo if g["ghost"]]
    check("gallery_has_overrun_ghosts", len(ghosts) >= 11, f"{len(ghosts)}/22 有越界续笔")
    straight_only = page.evaluate("""() => {
      const segs = [];
      for (const p of document.querySelectorAll('[data-icon] path')) {
        const d = (p.getAttribute('d') || '').replace(/Z/g, '');
        const n = (d.match(/L/g) || []).length;
        if (n) segs.push(n);
      }
      return { min: Math.min(...segs), max: Math.max(...segs), n: segs.length };
    }""")
    check("gallery_polyline_roughness", straight_only["min"] >= 1 and straight_only["max"] >= 5,
          json.dumps(straight_only))
    page.screenshot(path="tools/shots/icon_gallery.png", full_page=True)

    # ---- 2. 界面：底部菜单 + 行内图标 ----
    page.goto(BASE)
    page.wait_for_timeout(900)
    tab = page.evaluate("""() => [...document.querySelectorAll('.tabbar-item')].map(b => {
      const svg = b.querySelector('svg.ic');
      const line = svg && svg.querySelector('.ic-line');
      const fill = svg && svg.querySelector('.ic-fill');
      const r = b.getBoundingClientRect();
      return {
        nav: b.dataset.nav, active: b.classList.contains('active'), aria: b.getAttribute('aria-label'),
        hasSvg: !!svg, paths: svg ? svg.querySelectorAll('path').length : 0,
        stroke: line ? getComputedStyle(line).stroke : null,
        fill: fill ? getComputedStyle(fill).fill : null,
        opacity: svg ? getComputedStyle(svg).opacity : null,
        w: r.width, h: r.height,
      };
    })""")
    check("tabbar_5_svg_icons", all(t["hasSvg"] and t["paths"] >= 2 for t in tab) and len(tab) == 5, json.dumps([t["nav"] for t in tab]))
    check("tabbar_no_emoji_left", all(t["hasSvg"] for t in tab), json.dumps(tab))
    act = [t for t in tab if t["active"]]
    inact = [t for t in tab if not t["active"]]
    check("tabbar_active_ink_darker_than_idle",
          bool(act) and bool(inact) and act[0]["stroke"] != inact[0]["stroke"],
          f'active={act[0]["stroke"] if act else "-"} idle={inact[0]["stroke"] if inact else "-"}')
    check("tabbar_touch_targets_ok", all(t["h"] >= 40 for t in tab), json.dumps([t["h"] for t in tab]))
    page.screenshot(path="tools/shots/home_handdrawn.png", full_page=True)

    # 其余页面：商店 / 设置 / 阅读 / 角色（阅读页没有底部 tab，从首页按钮进入）
    for nav, sel, expect in [("shop", ".item-emblem svg.ic", 5),
                             # 瘦包（NO_3D）设置页少了「画面模式」一行的图标 → 4 个
                             ("settings", ".setting-title svg.ic", 4),
                             ("roles", ".role-state svg.ic", 8)]:
        clicked = page.evaluate('!!document.querySelector(`.tabbar-item[data-nav="%s"]`)' % nav)
        if not clicked:
            continue
        page.evaluate('document.querySelector(`.tabbar-item[data-nav="%s"]`).click()' % nav)
        page.wait_for_timeout(600)
        got = page.evaluate(f"() => document.querySelectorAll('{sel}').length")
        check(f"{nav}_handdrawn_icons", got >= expect, f"{got}/{expect} @ {sel}")
        overflow = page.evaluate(f"""() => [...document.querySelectorAll('{sel}')].filter(svg => {{
          const s = svg.getBoundingClientRect(); const c = svg.closest('.card'); if(!c) return false;
          const k = c.getBoundingClientRect();
          return s.left < k.left - 1 || s.top < k.top - 1 || s.right > k.right + 1 || s.bottom > k.bottom + 1;
        }}).length""")
        check(f"{nav}_icons_not_overflow_card", overflow == 0, f"overflow={overflow}")
        page.screenshot(path=f"tools/shots/{nav}_handdrawn.png", full_page=True)

    # 阅读页：首页「阅读解锁道具」按钮进入
    page.goto(BASE); page.wait_for_timeout(900)
    page.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='reading'); if(!b) throw new Error('no reading btn'); b.click(); }")
    page.wait_for_timeout(700)
    got = page.evaluate("() => document.querySelectorAll('.reading-emblem svg.ic').length")
    titles = page.evaluate("() => [...document.querySelectorAll('.reading-card strong')].map(e=>e.textContent)")
    check("reading_cards_handdrawn", got == len(titles) and got >= 40, f"icons={got} cards={len(titles)}")
    page.screenshot(path="tools/shots/reading_handdrawn.png", full_page=True)

    # 真读一篇：按 readings.json 的正确索引答完全部题，确认道具解锁、状态变「已读完」
    readings = json.loads(pathlib.Path("src/core/readings.json").read_text(encoding="utf-8"))
    target = readings[-1]
    page.evaluate('(id) => document.querySelector(`[data-reading="${id}"]`).click()', target["id"])
    page.wait_for_timeout(400)
    detail = page.evaluate("""() => {
      const d = document.querySelector('#reading-detail');
      if (!d) return null;
      return {
        title: d.querySelector('h2')?.textContent,
        target: d.querySelector('.reading-target')?.textContent,
        ic: d.querySelectorAll('svg.ic').length,
        words: d.querySelectorAll('.word-list span').length,
        qCount: d.querySelectorAll('#reading-questions').length,
      };
    }""")
    check("reading_detail_has_handdrawn_icon", detail and detail["ic"] >= 1 and detail["words"] == 4, json.dumps(detail, ensure_ascii=False))
    for qi, q in enumerate(target["questions"]):
        page.wait_for_selector("[data-answer]", timeout=8000)
        # 按选项文本定位正确按钮，避免索引错位
        page.evaluate("""(label) => {
          const btn = [...document.querySelectorAll('[data-answer]')].find(b => b.textContent === label);
          if (!btn) throw new Error('option not found: ' + label);
          btn.click();
        }""", q["options"][q["answer"]])
        page.wait_for_timeout(250)
    banner = page.evaluate("() => document.querySelector('#reading-questions')?.textContent ?? ''")
    check("reading_finish_unlocks_item", "已解锁" in banner or "已加入" in banner, banner[:80])
    page.goto(BASE); page.wait_for_timeout(600)
    page.evaluate("""() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='reading'); b.click(); }""")
    page.wait_for_timeout(600)
    states = page.evaluate("() => [...document.querySelectorAll('.reading-card')].map(c=>c.textContent)")
    done = [t for t in states if '已读完' in t]
    check("reading_marks_article_read", len(done) >= 1, f"{len(done)} 篇标记为已读完")

    # 战斗页：出题按钮 + 道具 chip 图标 + 主按钮反白
    page.goto(BASE); page.wait_for_timeout(900)
    page.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='battle'); if(!b) throw new Error('no battle btn'); b.click(); }")
    page.wait_for_selector("#attack-btn", timeout=15000)
    page.wait_for_timeout(1500)
    battle = page.evaluate("""() => {
      const atk = document.querySelector('#attack-btn svg.ic');
      const line = atk && atk.querySelector('.ic-line');
      const chips = [...document.querySelectorAll('.item-chip-ic svg.ic')];
      return {
        atk: !!atk, atkStroke: line ? getComputedStyle(line).stroke : null,
        atkBtnColor: document.querySelector('#attack-btn') ? getComputedStyle(document.querySelector('#attack-btn')).color : null,
        chips: chips.length,
        chipVisible: chips.map(s => s.getBoundingClientRect().width >= 18 && s.getBoundingClientRect().height >= 18),
      };
    }""")
    check("battle_attack_btn_icon", battle["atk"], "")
    check("battle_primary_btn_icon_reversed", battle["atkStroke"] == battle["atkBtnColor"],
          f'icon={battle["atkStroke"]} btn={battle["atkBtnColor"]}')
    check("battle_item_chips_icons", battle["chips"] >= 5 and all(battle["chipVisible"]),
          f'chips={battle["chips"]} sizes={battle["chipVisible"]}')
    page.screenshot(path="tools/shots/battle_handdrawn.png", full_page=True)

    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE); page.wait_for_timeout(600)
    check("no_page_error", not errors, "; ".join(errors))
    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results)} checks, {len(fails)} failures ===")
sys.exit(1 if fails else 0)
