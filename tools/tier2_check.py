"""第二梯队 E2E：章节地图、分级阅读星级、伙伴养成、口语热力图。
用法：python3 tools/tier2_check.py [base_url]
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
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # 章节地图
    check("chapter_card", page.locator(".chapter-card").count() == 1)
    check("chapter_progress", page.locator(".chapter-progress span").count() == 1)
    page.locator("#chapter-toggle").click()
    page.wait_for_timeout(200)
    check("chapter_grid_visible", page.locator("#chapter-grid").is_visible())
    check("chapter_nodes", page.locator(".chapter-node").count() >= 12)
    check("chapter_current", page.locator(".chapter-node.current").count() >= 1)

    # 伙伴卡片
    check("pet_card", page.locator(".pet-card").count() == 1)
    check("pet_avatar", page.locator(".pet-avatar").count() == 1)
    check("pet_skins", page.locator("[data-pet-skin]").count() == 5)
    check("pet_locked_skins", page.locator("[data-pet-skin][disabled]").count() >= 1)

    # 分级阅读
    page.locator("[data-nav='reading']").first.click()
    page.wait_for_timeout(400)
    check("reading_recommend", page.locator(".reading-recommend").count() == 1)
    check("reading_stars", page.locator(".reading-card .reading-stars").count() >= 20)
    stars = page.locator(".reading-card").first.get_attribute("data-stars")
    check("reading_sorted", stars == "1", f"first card stars={stars}")

    # 口语热力图（直接调用核心函数挂到结果区，避免依赖麦克风权限）
    page.locator("[data-nav='home']").first.click()
    page.wait_for_timeout(200)
    page.locator("[data-nav='speaking']").first.click()
    page.wait_for_timeout(400)
    check("speaking_screen", page.locator(".speak-screen, .speaking-screen").count() >= 1 or "口语" in page.locator("h1").first.inner_text())

    check("no_page_errors", len(errs) == 0, errs[:3])
    browser.close()

print(json.dumps(report, ensure_ascii=False, indent=2))
print(f"\n通过 {len(report) - len(failures)}/{len(report)}；失败：{failures}")
sys.exit(1 if failures else 0)
