"""最终实拍：手机端首页 / 阅读页 + 桌面端战斗页，用于核对手绘图标的整体观感。

用法：python3 tools/final_shots.py
"""
import json
import os
import pathlib

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
BASE = "http://127.0.0.1:4173/"
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "shots"

from playwright.sync_api import sync_playwright

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

QMAP = {}
for items in json.loads((ROOT / "src" / "core" / "questions.json").read_text(encoding="utf-8")).values():
    for q in items:
        if isinstance(q.get("options"), list) and isinstance(q.get("answer"), int):
            QMAP[(q["prompt"], tuple(q["options"]))] = q["answer"]
            bare = q["prompt"].replace("🔊", "").strip()
            QMAP.setdefault((bare, tuple(q["options"])), q["answer"])


def block_ext(route, request):
    if not request.url.startswith(("http://127.0.0.1", "file://")):
        route.abort()
        return
    route.continue_()


def answer_correct(page):
    idx = page.evaluate("""() => {
      const label = document.querySelector('.question-label')?.textContent?.trim() || '';
      const opts = [...document.querySelectorAll('[data-answer]')].map(b => b.textContent.trim());
      return { label, opts };
    }""")
    want = QMAP.get((idx["label"], tuple(idx["opts"])))
    if want is None:
        return False
    page.evaluate("(i) => document.querySelectorAll('[data-answer]')[i].click()", want)
    page.wait_for_timeout(400)
    return True


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=EXE if os.path.exists(EXE) else None,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )

    # 手机端：首页（含底部菜单）与阅读页
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.route("**/*", block_ext)
    page.goto(BASE)
    page.wait_for_timeout(1400)
    page.screenshot(path=str(OUT / "final_home_mobile.png"), full_page=True)

    page.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='reading'); if(b) b.click(); }")
    page.wait_for_timeout(900)
    page.screenshot(path=str(OUT / "final_reading_mobile.png"), full_page=True)
    ctx.close()

    # 桌面端：战斗页（出题按钮反白 + 道具栏）
    ctx = browser.new_context(viewport={"width": 1180, "height": 820}, device_scale_factor=2)
    page = ctx.new_page()
    page.route("**/*", block_ext)
    page.goto(BASE)
    page.wait_for_timeout(1200)
    page.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='battle'); if(b) b.click(); }")
    page.wait_for_selector("#attack-btn", timeout=20000)
    page.wait_for_timeout(1800)
    answered = 0
    for _ in range(3):
        if answer_correct(page):
            answered += 1
    page.wait_for_timeout(900)
    page.screenshot(path=str(OUT / "final_battle_desktop.png"), full_page=True)
    ctx.close()
    browser.close()

print("OK ->", ", ".join(f.name for f in [OUT / "final_home_mobile.png",
                                          OUT / "final_reading_mobile.png",
                                          OUT / "final_battle_desktop.png"]))
