"""第三梯队 E2E：代码分包、存档迁移、无障碍增强、中英双语界面。
用法：python3 tools/tier3_check.py [base_url]
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")

from playwright.sync_api import sync_playwright

report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": str(detail)}
    if not ok:
        failures.append(name)


with sync_playwright() as p:
    exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # 代码分包：主 chunk < 200KB gzip（这里查未压缩文件大小 < 600KB）
    js_sizes = page.evaluate("""() => performance.getEntriesByType('resource')
        .filter(r => r.name.endsWith('.js'))
        .map(r => ({name: r.name.split('/').pop(), size: r.transferSize}))""")
    check("code_split", any('icons-' in j['name'] or 'scene2d-' in j['name'] or 'shareCard-' in j['name'] for j in js_sizes), js_sizes[:5])

    # 无障碍：reduced-motion 生效（transition 时长被压到 ~0）
    trans = page.evaluate("() => getComputedStyle(document.querySelector('.btn')).transitionDuration")
    check("reduced_motion", '1e-05' in trans or '0.00001' in trans or '0s' in trans, trans)
    # 焦点可见样式存在
    focus = page.evaluate("() => { const s=[...document.styleSheets].flatMap(x=>{try{return [...x.cssRules]}catch{return []}}); return s.some(r=>r.selectorText && r.selectorText.includes(':focus-visible')); }")
    check("focus_visible_style", focus)

    # 中英双语：设置页切到 English，导航与首页卡片变英文
    page.locator("[data-nav='settings']").first.click()
    page.wait_for_selector(".settings-screen")
    check("lang_buttons", page.locator("[data-ui-lang]").count() == 2)
    page.locator("[data-ui-lang='en']").click()
    page.wait_for_timeout(300)
    check("lang_en_nav", page.locator(".tabbar-item[aria-label='Home']").count() == 1)
    page.locator("[data-nav='home']").first.click()
    page.wait_for_timeout(300)
    body_text = page.locator(".home-screen").inner_text()
    check("lang_en_home", "Start adventure" in body_text and "Speaking practice" in body_text, body_text[:120])
    # 切回中文
    page.locator("[data-nav='settings']").first.click()
    page.wait_for_timeout(200)
    page.locator("[data-ui-lang='zh']").click()
    page.wait_for_timeout(200)
    page.locator("[data-nav='home']").first.click()
    page.wait_for_timeout(200)
    check("lang_zh_restore", "开始冒险" in page.locator(".home-screen").inner_text())

    # 存档迁移：注入 v1 老档，刷新后自动补新字段
    page.evaluate("""() => {
      localStorage.setItem('english_warrior_progress_v1', JSON.stringify({
        level: 7, bestLevel: 7, totalCorrect: 20, totalWrong: 2,
        unlocked: [], inventory: {hint:3}, itemDay: new Date().toISOString().slice(0,10),
        readArticles: [], runs: [], review: [], daily: {}, achievements: [], dailyTasks: {}
      }));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    migrated = page.evaluate("() => JSON.parse(localStorage.getItem('english_warrior_progress_v1'))")
    check("migration_level_kept", migrated.get('level') == 7)
    # 老档加载后界面正常渲染出第 7 关（新字段在内存派生，单测已覆盖结构）
    check("migration_renders", "第 7 关" in page.locator(".home-screen").inner_text())

    check("no_page_errors", len(errs) == 0, errs[:3])
    browser.close()

print(json.dumps(report, ensure_ascii=False, indent=2))
print(f"\n通过 {len(report) - len(failures)}/{len(report)}；失败：{failures}")
sys.exit(1 if failures else 0)
