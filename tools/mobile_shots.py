"""移动端截图：竖屏战斗、横屏战斗、胜利遮罩。输出到 tools/shots/。

用法：python3 tools/mobile_shots.py [base_url]
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4173"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
os.makedirs(OUT, exist_ok=True)

from playwright.sync_api import sync_playwright

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

QMAP = {}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "core", "questions.json"), encoding="utf-8") as fh:
    for items in json.load(fh).values():
        for q in items:
            if isinstance(q.get("options"), list) and isinstance(q.get("answer"), int):
                QMAP[(q["prompt"], tuple(q["options"]))] = q["answer"]


def answer_correct(page):
    info = page.evaluate(
        "() => ({ p: document.querySelector('.question-label')?.textContent ?? '',"
        " o: [...document.querySelectorAll('[data-option]')].map(b => b.textContent.trim()) })"
    )
    idx = QMAP.get((info["p"], tuple(info["o"])))
    if idx is None:
        return
    page.evaluate(f"document.querySelectorAll('[data-option]')[{idx}].click()")
    page.wait_for_timeout(380)


def battle(page):
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.evaluate("localStorage.clear()")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.get_by_role("button", name="开始冒险").click()
    page.wait_for_selector("#attack-btn", timeout=20000)
    page.wait_for_timeout(2500)
    page.evaluate("document.querySelector('#attack-btn')?.click()")
    page.wait_for_selector("[data-option]", state="attached", timeout=20000)
    page.wait_for_timeout(300)


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=EXE if os.path.exists(EXE) else None,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    shots = []

    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    battle(page)
    f = os.path.join(OUT, "battle-portrait.png")
    page.screenshot(path=f, full_page=True)
    shots.append(f)
    f = os.path.join(OUT, "battle-portrait-fold.png")
    page.screenshot(path=f)  # 首屏
    shots.append(f)
    for _ in range(4):
        if not page.evaluate("!!document.querySelector('#battle-overlay.hidden')"):
            break
        page.evaluate("document.querySelector('#attack-btn')?.click()")
        page.wait_for_selector("[data-option]", state="attached", timeout=20000)
        page.wait_for_timeout(150)
        answer_correct(page)
        page.wait_for_timeout(1150)
    page.wait_for_timeout(400)
    f = os.path.join(OUT, "victory-overlay-portrait.png")
    page.screenshot(path=f)
    shots.append(f)
    ctx.close()

    ctx = browser.new_context(viewport={"width": 844, "height": 390}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    battle(page)
    f = os.path.join(OUT, "battle-landscape.png")
    page.screenshot(path=f)
    shots.append(f)
    ctx.close()

    browser.close()

print(json.dumps(shots, ensure_ascii=False, indent=2))
