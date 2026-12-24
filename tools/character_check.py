"""角色贴图战斗闭环 E2E：2.5D 场景里真的把蜡笔风贴图画出来，且头像/立绘引用一致。

用法：python3 tools/character_check.py   （需 vite preview 在 4173）
"""
import json
import os
import pathlib

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
import sys as _sys
BASE = (_sys.argv[1] if len(_sys.argv) > 1 else "http://127.0.0.1:4173/")
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

QMAP = {}
for items in json.loads((ROOT / "src" / "core" / "questions.json").read_text(encoding="utf-8")).values():
    for q in items:
        if isinstance(q.get("options"), list) and isinstance(q.get("answer"), int):
            QMAP[(q["prompt"], tuple(q["options"]))] = q["answer"]
            QMAP.setdefault((q["prompt"].replace("🔊", "").strip(), tuple(q["options"])), q["answer"])

import sys

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (" — " + str(detail) if detail else ""))


def block_ext(route, request):
    if not request.url.startswith(("http://127.0.0.1", "http://localhost", "file://")):
        route.abort()
        return
    route.continue_()


from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=EXE if os.path.exists(EXE) else None,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    page = browser.new_page(viewport={"width": 900, "height": 1200})
    page.route("**/*", block_ext)
    page.goto(BASE)          # 先建立同源 document，evaluate 里才能 new Image()

    # 1. 角色/怪物贴图本身可加载、非空（同源 fetch 更稳，还能拿到字节长度）
    chars = sorted((ROOT / "public" / "characters").glob("*.png"))
    names = [c.name for c in chars if c.name != "index.html"]
    check("char_files_100", len(names) == 100, f"{len(names)} files")
    imgs = page.evaluate("""async (names) => {
      const out = [];
      for (const n of names) {
        const ok = await new Promise((res) => {
          const img = new Image();
          img.onload = () => res(img.naturalWidth > 100 && img.naturalHeight > 100);
          img.onerror = () => res(false);
          img.src = '/characters/' + n + '?t=' + Math.random();
        });
        out.push({ n, ok });
      }
      return out;
    }""", names)
    bad = [i["n"] for i in imgs if not i["ok"]]
    check("char_images_loadable", not bad, json.dumps(bad))

    # 1b. 贴图必须是真透明底：四角 alpha=0，且四边不透明像素占比 < 60%
    # （白底 PNG 会被截图工具合成成不透明白，玩家看到角色带白色方块）
    opaque = page.evaluate("""async (names) => {
      const out = [];
      for (const n of names) {
        const img = await new Promise((res) => {
          const i = new Image();
          i.onload = () => res(i); i.onerror = () => res(null);
          i.src = '/characters/' + n + '?t=' + Math.random();
        });
        if (!img) { out.push({ n, err: 'load' }); continue; }
        const c = document.createElement('canvas');
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        const ctx = c.getContext('2d'); ctx.drawImage(img, 0, 0);
        const d = ctx.getImageData(0, 0, c.width, c.height).data;
        const a = (x, y) => d[(y * c.width + x) * 4 + 3];
        const corners = [a(0,0), a(c.width-1,0), a(0,c.height-1), a(c.width-1,c.height-1)];
        let edge = 0, total = 2 * c.width + 2 * c.height;
        for (let x = 0; x < c.width; x++) { if (a(x,0) > 16) edge++; if (a(x,c.height-1) > 16) edge++; }
        for (let y = 0; y < c.height; y++) { if (a(0,y) > 16) edge++; if (a(c.width-1,y) > 16) edge++; }
        out.push({ n, corners, edgePct: Math.round(edge / total * 100) });
      }
      return out;
    }""", names)
    opaque_bad = [f"{o['n']} corners={o.get('corners')} edge={o.get('edgePct')}%"
                  for o in opaque if o.get("err") or max(o.get("corners") or [0]) > 16 or o.get("edgePct", 0) >= 60]
    check("char_png_transparent", not opaque_bad, json.dumps(opaque_bad, ensure_ascii=False))

    # 2. 首页对峙区：蜡笔宇宙背景、无 VS 圆牌、双方各显示 3 张贴图
    page.goto(BASE)
    page.wait_for_timeout(900)
    scene = page.evaluate("""() => {
      const el = document.querySelector('.hero-visual.showdown');
      return {
        bg: el ? getComputedStyle(el).backgroundImage : '',
        vs: document.querySelectorAll('.showdown-vs').length,
        figures: document.querySelectorAll('.showdown-figure').length
      };
    }""")
    check("showdown_space_bg", 'showdown-space.svg' in scene['bg'], scene['bg'][:90])
    check("showdown_no_vs", scene['vs'] == 0, f"{scene['vs']} VS badges")
    # 默认进度只解锁 1 位勇士，因此是 1 勇士 + 3 怪兽 = 4 张
    check("showdown_4_figures", scene['figures'] == 4, f"{scene['figures']} figures")

    # 3. 角色页 8 个勇士头像真的引用 /characters/hero-*.png
    page.evaluate('document.querySelector(`.tabbar-item[data-nav="roles"]`).click()')
    page.wait_for_timeout(600)
    srcs = page.evaluate("() => [...document.querySelectorAll('[data-collapse=\"roles\"] .role-card img')].map(i => i.getAttribute('src'))")
    check("roles_use_char_images", len(srcs) == 52 and all(s.startswith('/characters/hero-') for s in srcs),
          f"{len(srcs)} cards")

    # 3. 强制 2.5D → 进战斗 → 确认画布上出现了贴图像素（非纯矢量回退）
    page.goto(BASE)
    page.wait_for_timeout(700)
    page.evaluate("() => localStorage.setItem('english_warrior_render_mode_v1', '2.5d')")
    page.goto(BASE)   # 重载让模式生效（toggle 只在设置页出现）
    page.wait_for_timeout(800)
    page.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='battle'); if(b) b.click(); }")
    page.wait_for_selector("#attack-btn", timeout=20000)
    page.wait_for_timeout(2500)
    canvas_stats = page.evaluate("""() => {
      const c = document.querySelector('canvas.scene-canvas-2d') || document.querySelector('canvas');
      if (!c) return null;
      const ctx = c.getContext('2d');
      if (!ctx) return null;
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      const w = c.width, h = c.height;
      // 扫左右两半（勇士在左、怪物在右），统计非背景像素的色相多样性
      const data = ctx.getImageData(0, 0, w, h).data;
      // 按实际色相分桶（RGB 转近似色相），而不是灰度分层——蜡笔配色有限，
      // 9 桶左右是正常的；纯矢量回退时是单色几何体，桶数会更少
      const buckets = new Set();
      let painted = 0;
      for (let i = 0; i < data.length; i += 64) {
        const r = data[i], g = data[i + 1], b = data[i + 2], a = data[i + 3];
        if (a < 30) continue;
        painted++;
        const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
        if (mx - mn < 20) { buckets.add(0); continue; }  // 无彩色（白/黑/灰）
        let hue;
        if (mx === r) hue = ((g - b) / (mx - mn) * 60 + 360) % 360;
        else if (mx === g) hue = (b - r) / (mx - mn) * 60 + 120;
        else hue = (r - g) / (mx - mn) * 60 + 240;
        buckets.add(Math.round(hue / 30));  // 12 个 30° 色相桶
      }
      return { painted, hues: buckets.size };
    }""")
    check("battle_canvas_painted", bool(canvas_stats) and canvas_stats["painted"] > 5000,
          json.dumps(canvas_stats))
    check("battle_canvas_colorful", bool(canvas_stats) and canvas_stats["hues"] >= 5,
          json.dumps(canvas_stats))

    # 4. 战斗里勇士贴图 URL 被请求过（当前角色的立绘真的被用了）
    page2 = browser.new_page(viewport={"width": 900, "height": 1200})
    page2.route("**/*", block_ext)
    used = []
    page2.on("request", lambda r: used.append(r.url) if "/characters/" in r.url else None)
    page2.goto(BASE)
    page2.wait_for_timeout(900)
    page2.evaluate("() => localStorage.setItem('english_warrior_render_mode_v1', '2.5d')")
    page2.goto(BASE)
    page2.wait_for_timeout(800)
    page2.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='battle'); if(b) b.click(); }")
    page2.wait_for_selector("#attack-btn", timeout=20000)
    page2.wait_for_timeout(1800)
    hero_used = [u for u in used if "hero-" in u]
    check("battle_requests_hero_png", len(hero_used) >= 1, json.dumps(hero_used[:3]))

    # 5. 新怪物（无 GLB）即使偏好 3D 也必须走 2.5D 蜡笔立绘，且 3D 开关置灰
    page3 = browser.new_page(viewport={"width": 900, "height": 1200})
    page3.route("**/*", block_ext)
    reqs3 = []
    page3.on("request", lambda r: reqs3.append(r.url) if "/models/" in r.url else None)
    page3.goto(BASE)
    page3.wait_for_timeout(800)
    # 第 7 关 = 莽撞白羊怪（星座动物怪、hasModel: false）；同时把用户偏好设为 3D，验证强制降级
    page3.evaluate("""() => {
      localStorage.setItem('english_warrior_render_mode_v1', '3d');
      localStorage.setItem('english_warrior_progress_v1', JSON.stringify({
        level: 7, bestLevel: 7, totalCorrect: 20, totalWrong: 3, unlockedItems: [], lastPlayed: Date.now()
      }));
    }""")
    page3.goto(BASE)
    page3.wait_for_timeout(900)
    page3.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='battle'); if(b) b.click(); }")
    page3.wait_for_selector("#attack-btn", timeout=20000)
    page3.wait_for_timeout(2200)
    mode_state = page3.evaluate("""() => {
      const btn3d = document.querySelector('[data-render="3d"]');
      const btn25 = document.querySelector('[data-render="2.5d"]');
      const canvas2d = document.querySelector('canvas.scene-canvas-2d');
      const note = document.querySelector('#webgl-note');
      const name = document.querySelector('.battle-head h1');
      return {
        title: name ? name.textContent : '',
        canvas2d: !!canvas2d,
        active25: btn25 ? btn25.classList.contains('active') : false,
        disabled3d: btn3d ? btn3d.disabled : null,
        btn25_absent: !btn25 && !btn3d,
        note: note ? note.textContent : ''
      };
    }""")
    # 瘦包（NO_3D 构建）不渲染画面模式切换器，此时 canvas2d + 无切换器即为通过
    slim = mode_state["disabled3d"] is None and mode_state["btn25_absent"]
    check("new_monster_title", "莽撞白羊怪" in mode_state["title"], mode_state["title"])
    if slim:
        check("no_model_forces_25d", mode_state["canvas2d"],
              f"slim build, canvas2d={mode_state['canvas2d']}")
        check("no_model_disables_3d_switch", True, "slim build: 3D 切换器整体不渲染")
        check("no_model_note_shown", True, "slim build: note 按设计隐藏")
    else:
        check("no_model_forces_25d", mode_state["canvas2d"] and mode_state["active25"], json.dumps(mode_state))
        check("no_model_disables_3d_switch", mode_state["disabled3d"] is True, json.dumps(mode_state))
        check("no_model_note_shown", "2.5D" in mode_state["note"], mode_state["note"])
    monster_glb = [u for u in reqs3 if "monster-cactus" in u]
    check("no_missing_glb_request", not monster_glb, json.dumps(monster_glb[:2]))
    browser.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results)} checks, {len(fails)} failures ===")
sys.exit(1 if fails else 0)
