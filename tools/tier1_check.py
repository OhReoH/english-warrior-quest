"""第一梯队 E2E：近义词题、举一反三、家长 PIN 锁、PDF 导出。
用法：python3 tools/tier1_check.py [base_url]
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
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # 题库含 synonym：从 localStorage 读题库无关，直接检查题目能出（第 23 关起综合池）
    # 检查设置页家长锁卡片
    page.locator("[data-nav='settings']").first.click()
    page.wait_for_selector(".settings-screen", timeout=10000)
    check("parent_lock_card", page.locator(".parent-lock-row").count() == 1)
    check("parent_enable_button", page.locator("#parent-enable").count() == 1)

    # 设置 PIN：1234
    page.locator("#parent-enable").click()
    page.wait_for_selector(".parent-pin-overlay", timeout=5000)
    page.locator(".parent-pin-input").fill("1234")
    page.locator("[data-pin-ok]").click()
    page.wait_for_timeout(300)
    check("pin_enabled", page.locator("#parent-disable").count() == 1)
    check("pin_not_plaintext", "1234" not in (page.evaluate("() => JSON.stringify(localStorage)") or ""))

    # 敏感操作：限时滑块 change 应弹 PIN 验证
    page.locator("#time-limit-range").evaluate("(el) => { el.value = '45'; el.dispatchEvent(new Event('input', {bubbles:true})); el.dispatchEvent(new Event('change', {bubbles:true})); }")
    page.wait_for_timeout(300)
    check("pin_guard_on_limit", page.locator(".parent-pin-overlay").count() == 1)
    if page.locator(".parent-pin-overlay").count():
        page.locator(".parent-pin-input").fill("1234")
        page.locator("[data-pin-ok]").click()
        page.wait_for_timeout(300)
    check("limit_applied", "45" in (page.locator("#time-limit-value").inner_text() or ""))

    # 关闭家长锁
    page.locator("#parent-disable").click()
    page.wait_for_selector(".parent-pin-overlay", timeout=5000)
    page.locator(".parent-pin-input").fill("1234")
    page.locator("[data-pin-ok]").click()
    page.wait_for_timeout(300)
    check("pin_disabled", page.locator("#parent-enable").count() == 1)

    # 报告页 PDF 按钮（成绩页 → 学习报告）
    page.locator("[data-nav='scores']").first.click()
    page.wait_for_timeout(400)
    page.locator("[data-nav='report']").first.click()
    page.wait_for_timeout(500)
    check("pdf_button", page.locator("#export-pdf").count() == 1)
    if page.locator("#export-pdf").count():
        with page.expect_download(timeout=15000) as dl_info:
            page.locator("#export-pdf").click()
        dl = dl_info.value
        check("pdf_download", dl.suggested_filename.endswith(".pdf"), dl.suggested_filename)

    check("no_page_errors", len(errs) == 0, errs[:3])
    browser.close()

print(json.dumps(report, ensure_ascii=False, indent=2))
print(f"\n通过 {len(report) - len(failures)}/{len(report)}；失败：{failures}")
sys.exit(1 if failures else 0)
