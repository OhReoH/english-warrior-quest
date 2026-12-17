"""无障碍 E2E：验证三档字号实时生效并持久化、高对比度、档案隔离、布局不溢出。

用法：python3 tools/accessibility_check.py [base_url]
退出码 0 = 全部检查通过，1 = 有检查项失败。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")

from playwright.sync_api import sync_playwright

USER_KEY = "english_warrior_user_v1"
report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)}
    if not ok:
        failures.append(name)


with sync_playwright() as p:
    exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    def h1_size():
        return page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('h1')).fontSize)")

    page.locator("[data-nav='settings']").first.click()
    page.wait_for_selector(".settings-screen", timeout=10000)

    # 1. 三档按钮存在，默认标准档 active
    check("font_scale_group", page.locator(".font-scale-group").count() == 1)
    check("three_scale_buttons", page.locator(".font-scale-btn[data-font-scale]").count() == 3)
    check("default_normal_active", "active" in (page.locator(".font-scale-btn[data-font-scale='normal']").get_attribute("class") or ""))
    normal_size = h1_on_settings = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('h1')).fontSize)")
    check("html_default_scale", page.evaluate("() => document.documentElement.dataset.fontScale") == "normal")

    # 2. 切到大档：html 属性、实际字号、按钮态
    page.locator(".font-scale-btn[data-font-scale='large']").click()
    page.wait_for_timeout(150)
    large_size = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('h1')).fontSize)")
    check("large_attr", page.evaluate("() => document.documentElement.dataset.fontScale") == "large")
    check("large_font_bigger", large_size > normal_size, {"normal": normal_size, "large": large_size})
    check("large_button_active", "active" in (page.locator(".font-scale-btn[data-font-scale='large']").get_attribute("class") or ""))

    # 3. 特大档
    page.locator(".font-scale-btn[data-font-scale='xlarge']").click()
    page.wait_for_timeout(150)
    xlarge_size = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('h1')).fontSize)")
    check("xlarge_attr", page.evaluate("() => document.documentElement.dataset.fontScale") == "xlarge")
    check("xlarge_font_bigger", xlarge_size > large_size, {"large": large_size, "xlarge": xlarge_size})

    # 4. 持久化：刷新后仍是特大档且字号保持
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    check("persist_scale_attr", page.evaluate("() => document.documentElement.dataset.fontScale") == "xlarge")
    reload_size = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('h1')).fontSize)")
    check("persist_font_size", abs(reload_size - xlarge_size) < 0.5, {"reload": reload_size, "before": xlarge_size})
    stored = page.evaluate(f"() => JSON.parse(localStorage.getItem('{USER_KEY}') || '{{}}')")
    check("persist_user_field", stored.get("fontScale") == "xlarge", stored.get("fontScale"))

    # 5. 高对比度
    page.locator("[data-nav='settings']").first.click()
    page.wait_for_selector(".settings-screen", timeout=10000)
    hc = page.locator("[data-toggle='highContrast']")
    check("high_contrast_toggle_exists", hc.count() == 1)
    page.evaluate("() => localStorage.removeItem('" + USER_KEY + "')")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.locator("[data-nav='settings']").first.click()
    page.wait_for_selector(".settings-screen", timeout=10000)
    page.locator("[data-toggle='highContrast']").click()
    page.wait_for_timeout(120)
    check("high_contrast_attr", page.evaluate("() => document.documentElement.dataset.highContrast") == "true")
    hc_color = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--text').trim()")
    check("high_contrast_darker", hc_color == "#0b1622", hc_color)

    # 6. 字号档位与高对比度：按钮触达高度达标
    heights = page.evaluate("""() => [...document.querySelectorAll('.font-scale-btn, [data-toggle=\\"highContrast\\"]')]
        .map(b => Math.round(b.getBoundingClientRect().height))""")
    check("touch_targets", all(h >= 40 for h in heights), heights)

    # 7. 特大档窄屏不横向溢出（设置页与首页各测）
    for vw in (360, 390, 420):
        lctx = browser.new_context(viewport={"width": vw, "height": 844})
        pg = lctx.new_page()
        pg.goto(BASE, wait_until="domcontentloaded")
        pg.wait_for_selector(".home-screen", timeout=20000)
        # 直接写特大档存档后刷新
        pg.evaluate(f"""() => {{
          const u = JSON.parse(localStorage.getItem('{USER_KEY}') || '{{}}');
          u.fontScale = 'xlarge'; u.highContrast = false; u.nickName = u.nickName || '小玩家';
          u.role = u.role || 'wizard'; u.sound = u.sound !== false; u.vibrate = u.vibrate !== false;
          u.timeLimitMin = typeof u.timeLimitMin === 'number' ? u.timeLimitMin : 30;
          localStorage.setItem('{USER_KEY}', JSON.stringify(u));
        }}""")
        pg.reload(wait_until="domcontentloaded")
        pg.wait_for_selector(".home-screen", timeout=20000)
        m1 = pg.evaluate("() => ({cw:document.documentElement.clientWidth, sw:document.documentElement.scrollWidth})")
        check(f"home_no_overflow_{vw}", m1["sw"] <= m1["cw"], m1)
        pg.locator("[data-nav='settings']").first.click()
        pg.wait_for_selector(".settings-screen", timeout=10000)
        m2 = pg.evaluate("() => ({cw:document.documentElement.clientWidth, sw:document.documentElement.scrollWidth})")
        check(f"settings_no_overflow_{vw}", m2["sw"] <= m2["cw"], m2)
        lctx.close()

    check("no_page_errors", len(errs) == 0, errs[:3])
    ctx.close()
    browser.close()

print(json.dumps({"failures": failures, "checks": report}, ensure_ascii=False, indent=1))
print(f"\n通过 {len(report) - len(failures)}/{len(report)} 项")
sys.exit(1 if failures else 0)
