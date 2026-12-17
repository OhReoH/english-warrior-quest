"""百宝箱 E2E：主页入口、六个分支（词汇测试 / 单位对照 / 数字表 / 动词表 / 口语短句 / 俚语词典）。

用法：python3 tools/toolbox_check.py [base_url]
需要先有预览服务在跑（如 python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim）。
退出码 0 = 全部检查通过，1 = 有检查项失败。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")  # 沙箱代理会劫持 127.0.0.1

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "..", "src", "core", "questions.json"), encoding="utf-8") as fh:
    BANK = json.load(fh)

PROGRESS_KEY = "english_warrior_progress_v1"

report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)}
    if not ok:
        failures.append(name)


def nav(page, target):
    page.locator(f"[data-nav='{target}']").first.click()
    page.wait_for_timeout(350)


with sync_playwright() as p:
    exe = os.path.expanduser(
        "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
        "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
    )
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    page = browser.new_page(viewport={"width": 900, "height": 900})
    console_errors = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)))

    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # 1. 主页有百宝箱入口
    check("home has toolbox entry", page.locator("[data-nav='toolbox']").count() > 0)

    # 2. 进入百宝箱：六个分支
    nav(page, "toolbox")
    check("toolbox page renders", page.locator(".toolbox-card").count() == 6,
          f"cards={page.locator('.toolbox-card').count()}")

    # 3. 词汇量测试：首屏出现第一题；答完 5 题（全选第一个选项）进入结算或下一级
    page.locator("[data-toolbox='vocab']").first.click()
    page.wait_for_timeout(400)
    check("vocab test starts", page.locator("#vocab-body .option").count() == 4)
    word_shown = page.locator("#vocab-body .question-label strong").inner_text()
    check("vocab shows an english word", word_shown.isascii() and len(word_shown) >= 2, f"word={word_shown}")
    for _ in range(5):
        opt = page.locator("#vocab-body .option").first
        if opt.count() == 0:
            break
        opt.click()
        page.wait_for_timeout(250)
    # 5 题结束后：要么进入「下一级」banner，要么出现估算结果
    body_text = page.inner_text("main")
    check("vocab test reaches level-2 or result",
          "进入「" in body_text or "估算词汇量约" in body_text,
          body_text[:120].replace("\n", " | "))
    # 结束测试按钮（若还在答题中）或结算按钮存在
    nav(page, "home")

    # 4. 单位对照
    nav(page, "toolbox")
    page.locator("[data-toolbox='units']").first.click()
    page.wait_for_timeout(400)
    tables = page.locator(".toolbox-table").count()
    check("units tables", tables >= 4, f"tables={tables}")
    check("units mention 英尺", "英尺" in page.inner_text("main"))
    check("units mention 加仑", "加仑" in page.inner_text("main"))
    nav(page, "toolbox")

    # 5. 数字读法表
    page.locator("[data-toolbox='numbers']").first.click()
    page.wait_for_timeout(400)
    chips = page.locator(".number-chip").count()
    check("numbers chips", chips >= 25, f"chips={chips}")
    check("numbers has million", "one million" in page.inner_text("main"))
    check("numbers has tips", "读数小窍门" in page.inner_text("main"))
    nav(page, "toolbox")

    # 6. 不规则动词表
    page.locator("[data-toolbox='verbs']").first.click()
    page.wait_for_timeout(400)
    rows = page.locator(".toolbox-table tbody tr").count()
    check("verbs rows", rows >= 20, f"rows={rows}")
    check("verbs has went", "went" in page.inner_text("main"))
    nav(page, "toolbox")

    # 7. 常用口语短句
    page.locator("[data-toolbox='phrases']").first.click()
    page.wait_for_timeout(400)
    cards = page.locator(".phrase-card").count()
    check("phrases cards", cards >= 15, f"cards={cards}")
    check("phrases has No worries", "No worries" in page.inner_text("main"))
    nav(page, "toolbox")

    # 8. 俚语词典：条数与题库 slang 数量一致
    page.locator("[data-toolbox='slangdict']").first.click()
    page.wait_for_timeout(400)
    dict_cards = page.locator(".phrase-card").count()
    check("slang dict count matches bank", dict_cards == len(BANK["slang"]),
          f"cards={dict_cards} bank={len(BANK['slang'])}")
    text = page.inner_text("main")
    check("slang dict shows piece of cake", "piece of cake" in text)
    check("slang dict shows chinese meaning", "很容易" in text)

    # 9. 俚语题能出现在战斗中（第 21-22 关 = slang 阶段）
    page.evaluate(
        """(key) => {
          localStorage.setItem(key, JSON.stringify({
            level: 21, bestLevel: 21, totalCorrect: 300, totalWrong: 60,
            unlocked: [], inventory: {hint:0, shield:0, double:0, heal:0, translate:0},
            readArticles: [], runs: [], review: [], daily: {}, achievements: [], dailyTasks: {}
          }));
        }""",
        PROGRESS_KEY,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    nav(page, "battle")
    page.wait_for_timeout(1200)
    battle_text = page.inner_text("main")
    check("battle stage is slang", "俚语" in battle_text, battle_text[:120].replace("\n", " | "))
    # 战斗页先要点击「出题」才出现第一题
    if page.locator("button:has-text('出题')").count() > 0:
        page.locator("button:has-text('出题')").first.click()
        page.wait_for_timeout(600)
    check("battle shows a slang question", "是什么意思" in page.inner_text("main"))

    # 10. 阅读挑战门仍然工作（第 20 关通关 → challengePending → 战斗入口跳阅读）
    page.evaluate(
        """(key) => {
          localStorage.setItem(key, JSON.stringify({
            level: 21, bestLevel: 21, totalCorrect: 300, totalWrong: 60,
            unlocked: [], inventory: {hint:0, shield:0, double:0, heal:0, translate:0},
            readArticles: [], runs: [], review: [], daily: {}, achievements: [], dailyTasks: {},
            challengePending: 20
          }));
        }""",
        PROGRESS_KEY,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    nav(page, "battle")
    page.wait_for_timeout(600)
    on_reading = page.locator(".reading-detail, .reading-grid").count() > 0
    check("challenge gate redirects battle to reading", on_reading)

    check("no console errors", not console_errors, "; ".join(console_errors[:3]))
    browser.close()

total = len(report)
ok_count = sum(1 for r in report.values() if r["ok"])
print(f"toolbox E2E: {ok_count}/{total} PASS")
for name, r in report.items():
    mark = "✅" if r["ok"] else "❌"
    print(f"  {mark} {name}" + (f" — {r['detail']}" if r["detail"] and not r["ok"] else ""))
sys.exit(1 if failures else 0)
