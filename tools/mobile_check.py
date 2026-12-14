"""移动端体验自检：真机视口下验证战斗页首屏可达、触控尺寸、结算遮罩与无 WebGL 兜底。

用法：python3 tools/mobile_check.py [base_url]
需要先有预览服务在跑（npm run preview → http://127.0.0.1:4173）。
退出码 0 = 全部检查通过，1 = 有检查项失败。

所有答题与通关都走游戏真实代码路径：脚本从 src/core/questions.json 反查每题的正确
选项索引，不向页面注入假数据，因此检查到的行为就是玩家实际会遇到的行为。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4173"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")  # 沙箱代理会劫持 127.0.0.1

from playwright.sync_api import sync_playwright

PHONE = {"width": 390, "height": 844}      # iPhone 竖屏
LANDSCAPE = {"width": 844, "height": 390}  # 横屏矮视口
HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

# (prompt, 选项元组) → 正确索引
QMAP = {}
with open(os.path.join(HERE, "..", "src", "core", "questions.json"), encoding="utf-8") as fh:
    for _items in json.load(fh).values():
        for _q in _items:
            if isinstance(_q.get("options"), list) and isinstance(_q.get("answer"), int):
                QMAP[(_q["prompt"], tuple(_q["options"]))] = _q["answer"]
                # 界面上听力题的 🔊 已换成手绘喇叭图标，读到的题干不带 🔊，
                # 所以同一题也要按去掉 🔊 的题干登记，脚本才能反查正确答案。
                bare = _q["prompt"].replace("🔊", "").strip()
                QMAP.setdefault((bare, tuple(_q["options"])), _q["answer"])

report: dict = {}
failures: list[str] = []


def check(name, ok, detail=""):
    entry = {"ok": bool(ok)}
    if detail:
        entry["detail"] = detail
    report[name] = entry
    if not ok:
        failures.append(f"{name}: {detail}")


def geo(page, sel):
    return page.evaluate(
        """(s) => { const el = document.querySelector(s); if (!el) return null;
        const r = el.getBoundingClientRect();
        return { top: Math.round(r.top), bottom: Math.round(r.bottom),
                 h: Math.round(r.height), w: Math.round(r.width) }; }""",
        sel,
    )


def open_page(browser, viewport):
    ctx = browser.new_context(
        viewport=viewport,
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                   "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    page = ctx.new_page()
    page.set_default_timeout(30000)
    errors = []
    page.on("console", lambda m: errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"[pageerror] {e}"))
    return ctx, page, errors


def show_question(page):
    """点「出题」并等选项出现。模型解码会阻塞主线程，失败时重试。"""
    for attempt in range(3):
        try:
            page.evaluate("document.querySelector('#attack-btn')?.click()")
            page.wait_for_selector("[data-option]", state="attached", timeout=20000)
            page.wait_for_timeout(200)
            return True
        except Exception:
            page.wait_for_timeout(2500)
    return False


def enter_battle(page):
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.get_by_role("button", name="开始冒险").click()
    page.wait_for_selector("#attack-btn", timeout=20000)
    # 首页预取生效时进度行可能在挂载后立刻隐藏，所以等「非可见进度」而不是等进度条出现
    try:
        page.wait_for_function(
            "() => { const r = document.querySelector('#load-row'); return !r || r.classList.contains('hidden'); }",
            timeout=60000,
        )
    except Exception:
        pass
    return show_question(page)


def answer_correct(page):
    """按题库反查正确选项并点击，返回结算文本（950ms 后会被自动跳题清空，须尽快采样）。"""
    info = page.evaluate(
        "() => ({ p: document.querySelector('.question-label')?.textContent ?? '',"
        " o: [...document.querySelectorAll('[data-option]')].map(b => b.textContent.trim()) })"
    )
    idx = QMAP.get((info["p"], tuple(info["o"])))
    if idx is None:
        return None
    page.evaluate(f"document.querySelectorAll('[data-option]')[{idx}].click()")
    page.wait_for_timeout(400)
    return page.evaluate("document.querySelector('#feedback')?.textContent ?? ''")


def play_to_victory(page, max_answers=12):
    for _ in range(max_answers):
        if page.evaluate("!document.querySelector('#battle-overlay.hidden')"):
            return True
        if page.evaluate("document.querySelectorAll('[data-option]').length") == 0 and not show_question(page):
            return False
        if answer_correct(page) is None:
            return False
        page.wait_for_timeout(1100)
    return not page.evaluate("!!document.querySelector('#battle-overlay.hidden')")


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=EXE if os.path.exists(EXE) else None,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )

    # --- A. 竖屏手机：首屏可达 + 真实答题闭环 + 真实通关遮罩 ---
    ctx, page, errs = open_page(browser, PHONE)
    vh = PHONE["height"]
    ok = enter_battle(page)
    check("portrait_battle_loads", ok)
    scene = geo(page, "#scene")
    opts = geo(page, ".options")
    check("portrait_scene_compact", bool(scene and scene["h"] <= vh * 0.35), json.dumps(scene))
    check("portrait_options_in_first_screen", bool(opts and opts["bottom"] <= vh),
          json.dumps({"vh": vh, "options": opts}))
    # 4 个选项总高 / 4 = 单个触控目标高度
    check("portrait_option_touch_target", bool(opts and opts["h"] / 4 >= 44), json.dumps(opts))

    if ok:
        before = [page.inner_text("#hero-hp-text"), page.inner_text("#monster-hp-text")]
        feedback = answer_correct(page) or ""
        mid = [page.inner_text("#hero-hp-text"), page.inner_text("#monster-hp-text")]
        page.wait_for_timeout(1300)
        auto_next = page.evaluate("document.querySelectorAll('[data-option]').length")
        check("portrait_answer_resolves",
              feedback.startswith("答对了") and int(mid[1]) < int(before[1]) and auto_next == 4,
              f"HP {before} -> {mid} · {feedback}")

    won = play_to_victory(page)
    check("portrait_victory_overlay", won)
    card = geo(page, ".overlay-card")
    btn = geo(page, "#next-level")
    check("portrait_overlay_centered_in_viewport",
          bool(card and btn and card["top"] >= 0 and card["bottom"] <= vh and btn["bottom"] <= vh),
          json.dumps({"vh": vh, "card": card, "btn": btn}))
    check("portrait_body_scroll_locked", page.evaluate("document.body.classList.contains('modal-open')"))
    page.evaluate("document.querySelector('#next-level')?.click()")
    page.wait_for_timeout(1500)
    check("portrait_overlay_close_unlocks_scroll",
          not page.evaluate("document.body.classList.contains('modal-open')"))
    check("portrait_next_level_rendered", page.evaluate(
        "!!document.querySelector('.battle-screen') &&"
        "(document.querySelector('.eyebrow')?.textContent ?? '').includes('第 2 关')"))
    # 通关后从战斗页返回首页：滚动锁定必须一并解除
    page.evaluate("document.querySelector('#leave-battle')?.click()")
    page.wait_for_timeout(800)
    check("portrait_leave_battle_unlocks_scroll",
          not page.evaluate("document.body.classList.contains('modal-open')")
          and bool(page.evaluate("!!document.querySelector('.home-screen')")))
    report["portrait_console_errors"] = errs
    ctx.close()

    # --- B. 横屏矮视口：场景压缩 + 选项在首屏内 ---
    ctx, page, errs = open_page(browser, LANDSCAPE)
    vh = LANDSCAPE["height"]
    ok = enter_battle(page)
    check("landscape_battle_loads", ok)
    scene = geo(page, "#scene")
    opts = geo(page, ".options")
    panel = geo(page, ".battle-panel")
    check("landscape_scene_compact", bool(scene and scene["h"] <= vh * 0.6), json.dumps(scene))
    check("landscape_options_in_first_screen", bool(opts and opts["bottom"] <= vh),
          json.dumps({"vh": vh, "options": opts, "panel": panel}))
    report["landscape_console_errors"] = errs
    ctx.close()

    # --- C. WebGL 不可用：降级为纯答题，不崩、可通关 ---
    ctx, page, errs = open_page(browser, PHONE)
    page.add_init_script(
        "const g=HTMLCanvasElement.prototype.getContext;"
        "HTMLCanvasElement.prototype.getContext=function(t){"
        "if(String(t).indexOf('webgl')===0)return null;return g.call(this,t);};"
    )
    ok = enter_battle(page)
    fallback = page.locator(".scene-fallback:not(.hidden)")
    toggle_el = page.locator("[data-render]")
    slim_build = toggle_el.count() == 0  # 瘦包（NO_3D）不渲染切换器与降级提示
    check("nowebgl_fallback_shown", slim_build or fallback.count() > 0,
          "slim build: 降级提示按设计隐藏" if slim_build else
          (fallback.inner_text()[:60] if fallback.count() else "未出现降级提示"))
    # 场景仍需渲染：应是 2D 画布（WebGL 被拦）并且真的画出了内容。
    # 2.5D 首帧由 requestAnimationFrame 驱动，进战斗瞬间可能还没画，轮询最多 8 秒。
    canvas_snippet = """() => { const c = document.querySelector('#scene canvas');
        if (!c) return { exists: false };
        const gl = c.getContext('webgl2') || c.getContext('webgl');
        const ctx = c.getContext('2d');
        let painted = false;
        if (ctx) {
          const d = ctx.getImageData(0, 0, c.width, c.height).data;
          const first = d[0] + ',' + d[1] + ',' + d[2];
          for (let i = 3; i < d.length; i += 400) {
            const v = d[i - 3] + ',' + d[i - 2] + ',' + d[i - 1];
            if (v !== first) { painted = true; break; }
          }
        }
        return { exists: true, webgl: !!gl, painted }; }"""
    try:
        page.wait_for_function(
            f"() => {{ const s = ({canvas_snippet})(); return s.exists && !s.webgl && s.painted; }}",
            timeout=8000,
        )
    except Exception:
        pass
    canvas_state = page.evaluate(canvas_snippet)
    check("nowebgl_2d_canvas_painted",
          bool(canvas_state.get("exists")) and not canvas_state.get("webgl")
          and canvas_state.get("painted"),
          json.dumps(canvas_state))
    toggle_active = page.evaluate(
        "document.querySelector('[data-render].active')?.dataset.render ?? ''"
    )
    check("nowebgl_toggle_synced_to_2_5d", slim_build or toggle_active == "2.5d",
          "slim build: 切换器整体不渲染" if slim_build else f"active={toggle_active}")
    check("nowebgl_battle_panel_alive", bool(page.evaluate("!!document.querySelector('.battle-panel')")))
    check("nowebgl_no_crash", not any("pageerror" in e for e in errs), "; ".join(errs[:3]))
    before = page.inner_text("#monster-hp-text")
    feedback = answer_correct(page) if ok else ""
    after = page.inner_text("#monster-hp-text")
    check("nowebgl_can_answer", bool(feedback and feedback.startswith("答对了") and int(after) < int(before)),
          f"monster {before} -> {after} · {feedback}")
    report["nowebgl_console_errors"] = errs
    ctx.close()

    # --- D. 听力音频在真实浏览器里可解码播放（edge-tts 换声后的回归检查） ---
    ctx, page, errs = open_page(browser, PHONE)
    page.goto(BASE, wait_until="domcontentloaded")
    samples = ["/audios/l_a.m4a", "/audios/l_z.m4a", "/audios/w_monkey.m4a",
               "/audios/s_ls43.m4a", "/audios/s_ls57.m4a", "/audios/bgm.m4a"]
    playable = page.evaluate(
        """(files) => Promise.all(files.map(f => new Promise((resolve) => {
            const a = new Audio();
            a.muted = true;
            const done = (ok, why) => resolve({ f, ok, why });
            a.addEventListener('canplaythrough', () => done(true, ''));
            a.addEventListener('error', () => done(false, 'decode error'));
            a.addEventListener('loadedmetadata', () => {});
            a.src = f;
            setTimeout(() => done(false, 'timeout'), 8000);
        })))""",
        samples,
    )
    bad = [p for p in playable if not p["ok"]]
    check("audio_playable_in_browser", not bad, json.dumps(bad or [p["f"] for p in playable]))
    durations = page.evaluate(
        """(files) => Promise.all(files.map(f => new Promise((resolve) => {
            const a = new Audio(); a.muted = true; a.preload = 'metadata';
            a.addEventListener('loadedmetadata', () => resolve({ f, d: a.duration }));
            a.addEventListener('error', () => resolve({ f, d: -1 }));
            a.src = f; setTimeout(() => resolve({ f, d: -2 }), 8000);
        })))""",
        samples,
    )
    check("audio_duration_reasonable",
          all(0.4 <= d["d"] <= 8.5 for d in durations),
          json.dumps({d["f"].rsplit("/", 1)[-1]: round(d["d"], 2) for d in durations}))
    report["audio_console_errors"] = errs
    ctx.close()

    browser.close()

report["failures"] = failures
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(1 if failures else 0)
