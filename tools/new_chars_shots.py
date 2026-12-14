"""新角色实拍：16 位勇士解锁墙 + 第 9 关新怪兽（仙人掌怪）战斗页。

用法：python3 tools/new_chars_shots.py
"""
import os
import pathlib

os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
BASE = "http://127.0.0.1:4173/"
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "shots"

from playwright.sync_api import sync_playwright

EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)


def block_ext(route, request):
    if not request.url.startswith(("http://127.0.0.1", "file://")):
        route.abort()
        return
    route.continue_()


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=EXE if os.path.exists(EXE) else None,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )

    # 1) 桌面端角色页：解锁到 30 关，16 位勇士全解锁
    ctx = browser.new_context(viewport={"width": 1180, "height": 900}, device_scale_factor=2)
    page = ctx.new_page()
    page.route("**/*", block_ext)
    page.goto(BASE)
    page.wait_for_timeout(700)
    page.evaluate("""() => {
      localStorage.setItem('english_warrior_render_mode_v1', '2.5d');
      localStorage.setItem('english_warrior_progress_v1', JSON.stringify({
        level: 31, bestLevel: 31, totalCorrect: 80, totalWrong: 8, unlockedItems: [], lastPlayed: Date.now()
      }));
    }""")
    page.goto(BASE)
    page.wait_for_timeout(900)
    page.evaluate('document.querySelector(`.tabbar-item[data-nav="roles"]`).click()')
    page.wait_for_timeout(1400)
    page.screenshot(path=str(OUT / "new_roles_16.png"), full_page=True)
    ctx.close()

    # 2) 第 9 关（仙人掌怪）战斗页 —— 新怪兽蜡笔立绘
    ctx = browser.new_context(viewport={"width": 1180, "height": 900}, device_scale_factor=2)
    page = ctx.new_page()
    page.route("**/*", block_ext)
    page.goto(BASE)
    page.wait_for_timeout(700)
    page.evaluate("""() => {
      localStorage.setItem('english_warrior_render_mode_v1', '2.5d');
      localStorage.setItem('english_warrior_progress_v1', JSON.stringify({
        level: 9, bestLevel: 9, totalCorrect: 24, totalWrong: 3, unlockedItems: [], lastPlayed: Date.now()
      }));
    }""")
    page.goto(BASE)
    page.wait_for_timeout(900)
    page.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='battle'); if(b) b.click(); }")
    page.wait_for_selector("#attack-btn", timeout=20000)
    page.wait_for_timeout(2400)
    page.screenshot(path=str(OUT / "new_battle_cactus.png"), full_page=True)
    ctx.close()

    # 3) 第 16 关（单词狼）但用新勇士「勇气骑士」——新立绘上场
    ctx = browser.new_context(viewport={"width": 1180, "height": 900}, device_scale_factor=2)
    page = ctx.new_page()
    page.route("**/*", block_ext)
    page.goto(BASE)
    page.wait_for_timeout(700)
    page.evaluate("""() => {
      localStorage.setItem('english_warrior_render_mode_v1', '2.5d');
      localStorage.setItem('english_warrior_user_v1', JSON.stringify({
        nickName: '小玩家', role: 'knight', sound: true, vibrate: true, timeLimit: true
      }));
      localStorage.setItem('english_warrior_progress_v1', JSON.stringify({
        level: 16, bestLevel: 16, totalCorrect: 40, totalWrong: 5, unlockedItems: [], lastPlayed: Date.now()
      }));
    }""")
    page.goto(BASE)
    page.wait_for_timeout(900)
    page.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.dataset.nav==='battle'); if(b) b.click(); }")
    page.wait_for_selector("#attack-btn", timeout=20000)
    page.wait_for_timeout(2400)
    page.screenshot(path=str(OUT / "new_battle_knight.png"), full_page=True)
    ctx.close()

    browser.close()

print("OK ->", ", ".join(f for f in ("new_roles_16.png", "new_battle_cactus.png", "new_battle_knight.png")))
