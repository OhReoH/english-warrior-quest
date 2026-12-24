"""百宝箱 E2E：主页入口、十四个分支（词汇测试 / 单位对照 / 数字表 / 动词表 / 时态转换器 / 时间表达表 / 口语短句 / 俚语词典 / 错题闪卡 / 情景对话 / 单位换算 / 主题词图鉴 / 词缀卡 / 学习里程碑）。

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
    # 本地测试服务器 + Service Worker 并发时，浏览器会记录 ERR_CONNECTION_RESET 资源噪音；禁用 SW 后为零，非应用错误
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" and "ERR_CONNECTION_RESET" not in m.text else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)))

    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # 1. 主页有百宝箱入口
    check("home has toolbox entry", page.locator("[data-nav='toolbox']").count() > 0)

    # 2. 进入百宝箱：十八个分支（含生词本 + 生词快闪测试）
    nav(page, "toolbox")
    check("toolbox page renders", page.locator(".toolbox-card").count() == 18,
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

    # 6b. 时态转换器：五类各 2 题，首题可答、显示提示、能进入下一题
    page.locator("[data-toolbox='tense']").first.click()
    page.wait_for_timeout(400)
    check("tense trainer starts", page.locator("[data-tense-answer]").count() == 4,
          f"options={page.locator('[data-tense-answer]').count()}")
    check("tense shows a blank sentence", "___" in page.locator(".question-label").inner_text())
    check("tense shows category chip", page.locator(".tense-chip").count() == 1)
    page.locator("[data-tense-answer]").first.click()
    page.wait_for_timeout(250)
    check("tense feedback appears", page.locator(".tense-feedback").count() == 1)
    check("tense feedback has hint", len(page.locator(".tense-feedback span").inner_text()) > 5)
    page.locator("#tense-next").click()
    page.wait_for_timeout(250)
    check("tense advances to question 2", "第 2/10 题" in page.inner_text("main"),
          page.inner_text("main")[:100].replace("\n", " | "))
    nav(page, "toolbox")

    # 6c. 时间表达表：五组表格、朗读按钮与读数提示
    page.locator("[data-toolbox='time']").first.click()
    page.wait_for_timeout(400)
    time_tables = page.locator(".toolbox-table").count()
    check("time tables", time_tables >= 5, f"tables={time_tables}")
    time_text = page.inner_text("main")
    for token in ["one o'clock", "Monday", "January", "a quarter past one"]:
        check(f"time has {token}", token in time_text)
    speak_buttons = page.locator(".time-speak").count()
    check("time speak buttons", speak_buttons >= 30, f"buttons={speak_buttons}")
    check("time has tips", "时间小窍门" in time_text)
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

    # 8b. 错题闪卡：注入两条到期错题，验证翻面与推进
    page.evaluate(
        """(key) => {
          const now = Date.now();
          localStorage.setItem(key, JSON.stringify({
            level: 3, bestLevel: 3, totalCorrect: 30, totalWrong: 10,
            unlocked: [], inventory: {hint:0, shield:0, double:0, heal:0, translate:0},
            readArticles: [], runs: [],
            review: [
              {id:'ca01', stage:0, wrongCount:1, correctCount:0, lastWrongAt:now, dueAt:now-1000},
              {id:'ca02', stage:0, wrongCount:1, correctCount:0, lastWrongAt:now, dueAt:now-1000}
            ],
            daily: {}, achievements: [], dailyTasks: {}, vocabDone: false
          }));
        }""",
        PROGRESS_KEY,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    nav(page, "toolbox")
    page.locator("[data-toolbox='flashcards']").first.click()
    page.wait_for_timeout(400)
    check("flashcards show due card", page.locator("#flashcard-flip").count() == 1)
    check("flashcards show prompt", "NOT" in page.locator(".question-label").inner_text())
    page.locator("#flashcard-flip").click()
    page.wait_for_timeout(250)
    check("flashcards flip reveals answer", page.locator("#flashcard-ok").count() == 1)
    check("flashcards flip shows hint", len(page.locator(".flashcard .muted").all_inner_texts()) >= 1)
    page.locator("#flashcard-ok").click()
    page.wait_for_timeout(250)
    check("flashcards advance to card 2", "第 2/2 张" in page.inner_text("main"),
          page.inner_text("main")[:100].replace("\n", " | "))
    nav(page, "toolbox")

    # 8c. 情景对话：六个场景、对方台词与跟读按钮
    page.locator("[data-toolbox='dialogue']").first.click()
    page.wait_for_timeout(400)
    check("dialogue renders scene", page.locator(".dialogue-card").count() == 1)
    check("dialogue has two roles", page.locator(".dialogue-line").count() == 2)
    check("dialogue has speak buttons", page.locator(".dialogue-card .time-speak").count() >= 2)
    check("dialogue shows scene title", "文具店购物" in page.inner_text("main"))
    nav(page, "toolbox")

    # 8d. 单位换算器：切到长度，1 米 = 100 厘米
    page.locator("[data-toolbox='converter']").first.click()
    page.wait_for_timeout(400)
    check("converter renders", page.locator(".converter-card").count() == 1)
    default_result = page.locator("#conv-result").inner_text()
    check("converter default length result", "=" in default_result and "米" in default_result,
          default_result)
    # 显式选 米 → 厘米，验证倍率换算准确
    page.locator("#conv-from").select_option("m")
    page.locator("#conv-to").select_option("cm")
    page.wait_for_timeout(200)
    check("converter m to cm", "100 厘米" in page.locator("#conv-result").inner_text(),
          page.locator("#conv-result").inner_text())
    # 温度：100 摄氏度 = 212 华氏度（仿射公式）
    page.locator("#conv-group").select_option("5")
    page.wait_for_timeout(250)
    page.locator("#conv-from").select_option("c")
    page.locator("#conv-to").select_option("f")
    page.locator("#conv-value").fill("100")
    page.wait_for_timeout(200)
    check("converter temp c to f", "212 华氏度" in page.locator("#conv-result").inner_text(),
          page.locator("#conv-result").inner_text())
    page.locator("#conv-group").select_option("1")  # 重量
    page.wait_for_timeout(300)
    check("converter switch weight group", "千克" in page.locator("#conv-from").inner_text() or "克" in page.inner_text("main"))
    nav(page, "toolbox")

    # 8e. 主题词图鉴：主题页签、词条与异类标记
    page.locator("[data-toolbox='themes']").first.click()
    page.wait_for_timeout(400)
    check("themes renders tabs", page.locator(".theme-tab").count() >= 10,
          f"tabs={page.locator('.theme-tab').count()}")
    check("themes renders words", page.locator(".theme-word").count() >= 5)
    check("themes marks odd word", page.locator(".theme-word.odd").count() >= 1)
    page.locator(".theme-tab").nth(1).click()
    page.wait_for_timeout(250)
    check("themes switch tab", "·" in page.locator(".card h2").first.inner_text())
    nav(page, "toolbox")

    # 8f. 词缀卡：12 张卡，点击翻出例词
    page.locator("[data-toolbox='affixes']").first.click()
    page.wait_for_timeout(400)
    check("affix cards count", page.locator(".affix-card").count() == 12,
          f"cards={page.locator('.affix-card').count()}")
    check("affix shows un- prefix", "un-" in page.inner_text("main"))
    page.locator(".affix-card").first.click()
    page.wait_for_timeout(200)
    check("affix flip shows examples", page.locator(".affix-examples").first.is_visible())
    nav(page, "toolbox")

    # 8g. 学习里程碑：从进度派生，显示完成数
    page.locator("[data-toolbox='milestones']").first.click()
    page.wait_for_timeout(400)
    check("milestones render", page.locator(".milestone").count() == 10,
          f"cards={page.locator('.milestone').count()}")
    check("milestones show unlocked count", "已解锁" in page.inner_text("main"))
    check("milestones reflect progress", "30/100" in page.inner_text("main"),
          page.inner_text("main")[:160].replace("\n", " | "))
    nav(page, "toolbox")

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
