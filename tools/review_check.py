"""错题本 / 间隔复习界面的 E2E 自检。

前置：先构建并起本地服务，例如
    VITE_NO_3D=1 npx vite build --outDir dist-slim
    npx vite preview --outDir dist-slim --port 4173
运行：python3 tools/review_check.py [base_url]

覆盖 21 项：首页入口卡与到期/作答/打卡文案、按钮文案、错题本五格统计、
14 天点阵与深浅分级、练习中/已掌握表格、复习练习流程（答对升档、答错回落、
结束后回到统计）、存档阶段变化、单词本、清空入口、返回导航、控制台无报错。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:4173/"
DAY = 86400000
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 本机 Playwright 缓存里的浏览器版本与已装 playwright 未必对应，找不到时显式指定可执行文件
CANDIDATES = [
    "/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing",
    "/Users/reo.he/Library/Caches/ms-playwright/chromium_headless_shell-1254/chrome-headless-shell-mac-arm64/chrome-headless-shell",
]


def day_key(offset: int) -> str:
    return (dt.date.today() - dt.timedelta(days=offset)).strftime("%Y-%m-%d")


def main() -> int:
    bank = json.load(open(os.path.join(REPO, "src/core/questions.json")))
    answer_of = {q["id"]: q["answer"] for group in bank.values() for q in group}
    options_of = {q["id"]: len(q["options"]) for group in bank.values() for q in group}
    # 四个真实题库 id：到期 stage0 / 到期 stage1 / 未到期 / 已掌握
    due0 = bank["vowel"][0]["id"]
    due1 = bank["translate"][1]["id"]
    future = bank["spelling"][2]["id"]
    mastered = bank["sentence"][3]["id"]
    a_due0 = answer_of[due0]
    wrong_due1 = next(i for i in range(options_of[due1]) if i != answer_of[due1])

    now = time.time() * 1000
    progress = {
        "level": 3,
        "bestLevel": 3,
        "totalCorrect": 20,
        "totalWrong": 5,
        "unlocked": ["hint"],
        "inventory": {"hint": 3, "shield": 0, "double": 0, "heal": 0, "translate": 0},
        "readArticles": ["r-hint"],
        "itemDay": day_key(0),  # 道具当天有效：存档标记为今天，避免加载时库存被清零
        "runs": [],
        "review": [
            {"id": due0, "stage": 0, "wrongCount": 2, "correctCount": 0,
             "lastWrongAt": now - 2 * DAY, "dueAt": now - DAY},
            {"id": due1, "stage": 1, "wrongCount": 1, "correctCount": 1,
             "lastWrongAt": now - 4 * DAY, "dueAt": now - 1000},
            {"id": future, "stage": 1, "wrongCount": 1, "correctCount": 1,
             "lastWrongAt": now - 4 * DAY, "dueAt": now + 2 * DAY},
            {"id": mastered, "stage": 3, "wrongCount": 1, "correctCount": 3,
             "lastWrongAt": now - 10 * DAY, "dueAt": now + 27 * DAY},
        ],
        "daily": {
            day_key(0): {"answered": 4, "correct": 3, "review": 1},
            day_key(1): {"answered": 6, "correct": 5, "review": 0},
            day_key(2): {"answered": 3, "correct": 1, "review": 0},
        },
    }

    checks: dict[str, object] = {}
    console_errors: list[str] = []

    with sync_playwright() as playwright:
        launch_kwargs: dict[str, object] = {}
        exe = next((p for p in CANDIDATES if os.path.exists(p)), None)
        if exe:
            launch_kwargs["executable_path"] = exe
        browser = playwright.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={"width": 900, "height": 1100})
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))

        page.goto(BASE)
        page.wait_for_selector(".home-screen")
        checks["home_review_card"] = page.locator(".review-card").count() == 1

        page.evaluate("p => localStorage.setItem('english_warrior_progress_v1', JSON.stringify(p))", progress)
        page.reload()
        page.wait_for_selector(".home-screen")

        due_text = page.locator(".review-card .review-due").inner_text()
        muted_text = page.locator(".review-card .muted").inner_text()
        checks["home_due_text"] = "2 道错题到期" in due_text
        checks["home_daily_text"] = "今天作答 4 题" in muted_text
        checks["home_streak_text"] = "连续打卡 3 天" in muted_text
        checks["home_review_btn_label"] = "复习 2 题" in page.locator(".review-card button").inner_text()

        page.click(".review-card button")
        page.wait_for_selector(".review-table")
        checks["review_page_shown"] = "错题本" in page.locator("h1").first.inner_text()
        tiles = [t.strip() for t in page.locator(".score-tile strong").all_inner_texts()]
        checks["review_tiles"] = tiles[:5] == ["2", "1", "1", "3", "4/3"]
        checks["streak_dots_14"] = page.locator(".streak-dot").count() == 14
        # 注入的三天：今天 3/4=75% → level-2；昨天 5/6=83% → level-3；前天 1/3=33% → level-1
        checks["streak_levels"] = (
            page.locator(".streak-dot.level-3").count() == 1
            and page.locator(".streak-dot.level-2").count() == 1
            and page.locator(".streak-dot.level-1").count() == 1
            and page.locator(".streak-dot.level-0").count() == 11
        )
        tables = page.locator("table.review-table")
        checks["learning_rows"] = tables.first.locator("tbody tr").count() == 1
        checks["mastered_rows"] = tables.nth(1).locator("tbody tr").count() == 1
        checks["review_start_btn"] = page.locator("#review-start").count() == 1
        checks["word_book"] = page.locator(".word-list span").count() > 0
        checks["clear_btn"] = page.locator("#review-clear").count() == 1

        # 复习练习：第 1 题（到期更久）答对升档，第 2 题答错回落 stage 0
        page.click("#review-start")
        page.wait_for_selector("[data-review-option]")
        checks["practice_first_index"] = "第 1/2 题" in page.inner_text("#review-practice")
        checks["practice_shows_history"] = "错过 2 次" in page.inner_text("#review-practice")

        page.click(f"[data-review-option='{a_due0}']")
        page.wait_for_selector(".option.correct")
        checks["practice_correct_feedback"] = "答对了" in page.inner_text("#review-feedback")

        page.wait_for_timeout(1300)
        checks["practice_advance"] = "第 2/2 题" in page.inner_text("#review-practice")
        page.click(f"[data-review-option='{wrong_due1}']")
        page.wait_for_selector(".option.wrong")
        checks["practice_wrong_feedback"] = "重新从 1 天后开始练" in page.inner_text("#review-feedback")

        page.wait_for_timeout(1300)
        practice_text = page.inner_text("#review-practice")
        checks["practice_done_banner"] = "复习结束" in practice_text
        checks["practice_score"] = "答对 1/2" in practice_text
        page.wait_for_timeout(1900)  # 自动回到统计视图
        checks["practice_returns"] = page.locator(".score-tile").count() == 5

        saved = page.evaluate("JSON.parse(localStorage.getItem('english_warrior_progress_v1'))")
        by_id = {e["id"]: e for e in saved["review"]}
        checks["saved_stage_up"] = by_id.get(due0, {}).get("stage") == 1
        checks["saved_stage_reset"] = by_id.get(due1, {}).get("stage") == 0
        checks["saved_daily"] = saved["daily"][day_key(0)]["answered"] == 6

        page.click("[data-nav=home]")
        page.wait_for_selector(".home-screen")
        checks["back_home"] = True

        os.makedirs(os.path.join(REPO, "tools/shots"), exist_ok=True)
        page.click(".review-card button")
        page.wait_for_selector(".review-table")
        page.screenshot(path=os.path.join(REPO, "tools/shots/review_page.png"), full_page=True)
        browser.close()

    # 本地测试服务器 + Service Worker 并发时，浏览器会记录 ERR_CONNECTION_RESET 资源噪音；禁用 SW 后为零，非应用错误
    checks["console_errors"] = [e for e in console_errors if "favicon" not in e.lower() and "ERR_CONNECTION_RESET" not in e]

    print(json.dumps(checks, ensure_ascii=False, indent=1))
    failures = [k for k, v in checks.items() if v is False or (isinstance(v, list) and v)]
    print(f"TOTAL: {len(checks)}  FAILURES: {failures if failures else 'none'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
