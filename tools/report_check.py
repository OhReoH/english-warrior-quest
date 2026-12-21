"""学习报告看板 E2E：验证入口、概览、14 天趋势、打卡日历、错题分布与成长进度。

用法：python3 tools/report_check.py [base_url]
需要先有预览服务在跑（如 python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim）。
退出码 0 = 全部检查通过，1 = 有检查项失败。
"""
import json
import os
import re
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")  # 沙箱代理会劫持 127.0.0.1

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "..", "src", "core", "questions.json"), encoding="utf-8") as fh:
    BANK = json.load(fh)
with open(os.path.join(HERE, "..", "src", "core", "readings.json"), encoding="utf-8") as fh:
    READINGS = json.load(fh)
# 徽章总数从源码动态解析，避免硬编码（徽章扩充后自动跟随）
with open(os.path.join(HERE, "..", "src", "core", "achievements.ts"), encoding="utf-8") as fh:
    BADGE_TOTAL = len(re.findall(r"id:\s*'", fh.read()))

PROGRESS_KEY = "english_warrior_progress_v1"
VOWEL_ID = BANK["vowel"][0]["id"]
MATH_ID = BANK["math"][0]["id"]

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

    # 注入带学习痕迹的存档：今天答对 6/8、连续打卡、2 道错题、2 篇阅读、2 枚徽章
    page.evaluate(
        """({key, vowelId, mathId, readId}) => {
          const d = new Date();
          const day = `${d.getFullYear()}-${`${d.getMonth()+1}`.padStart(2,'0')}-${`${d.getDate()}`.padStart(2,'0')}`;
          const now = Date.now();
          const data = {
            level: 7, bestLevel: 9, totalCorrect: 106, totalWrong: 34,
            unlocked: ['hint','heal'], inventory: {hint:2, shield:1, double:0, heal:3, translate:0},
            itemDay: day,
            readArticles: [readId], runs: [],
            review: [
              {id: vowelId, stage:0, wrongCount:2, correctCount:0, lastWrongAt:now, dueAt:now},
              {id: vowelId, stage:1, wrongCount:1, correctCount:1, lastWrongAt:now, dueAt:now},
              {id: mathId, stage:0, wrongCount:1, correctCount:0, lastWrongAt:now, dueAt:now}
            ],
            daily: { [day]: {answered:8, correct:6, review:0, read:0} },
            achievements: ['stage5','answer100'], dailyTasks: {}
          };
          localStorage.setItem(key, JSON.stringify(data));
        }""",
        {"key": PROGRESS_KEY, "vowelId": VOWEL_ID, "mathId": MATH_ID, "readId": READINGS[0]["id"]},
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # —— 首页入口 ——
    home_entry = page.locator("[data-nav='report']").count()
    check("home_report_entry", home_entry >= 1, f"{home_entry} 个入口")
    nav(page, "report")
    page.wait_for_selector(".report-screen", timeout=10000)
    check("report_page_renders", True)

    # —— 概览数字卡 ——
    tiles = page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('.score-tile')].map(t => [
          t.querySelector('span')?.textContent ?? '', t.querySelector('strong')?.textContent ?? ''
        ]))"""
    )
    check("report_summary_cards", tiles.get("累计作答") == "140" and tiles.get("答对率") == "76%"
          and tiles.get("已掌握错题") == "0" and tiles.get("道具种类") == "3", json.dumps(tiles, ensure_ascii=False))

    # —— 14 天趋势图 ——
    cols = page.locator(".trend-col")
    check("report_trend_14_cols", cols.count() == 14, f"{cols.count()} 列")
    check("report_trend_today_bar", page.evaluate(
        """() => { const c = [...document.querySelectorAll('.trend-col')].pop();
          const b = c?.querySelector('.trend-bar');
          return !!b && !b.classList.contains('empty') && parseFloat(b.style.height) > 0; }"""
    ), "今天柱子应非空")
    check("report_trend_empty_days", page.evaluate(
        """() => [...document.querySelectorAll('.trend-col')].slice(0,13)
          .every(c => c.querySelector('.trend-bar')?.classList.contains('empty'))"""
    ), "前 13 天无数据应为空柱")

    # —— 本月打卡日历 ——
    cells = page.locator(".cal-cell")
    in_month = page.locator(".cal-cell:not(.pad)")
    check("report_calendar_cells", in_month.count() >= 28, f"当月 {in_month.count()} 格")
    check("report_calendar_today_intensity", page.evaluate(
        """() => { const d = new Date();
          const cell = [...document.querySelectorAll('.cal-cell')].find(c =>
            c.textContent.trim() === String(d.getDate()) && !c.classList.contains('pad'));
          return cell ? cell.className : ''; }"""
    ).find("level-2") >= 0, "今天 6/8=75% 应为中强度 level-2")

    # —— 错题分布 ——
    weak = page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('.weak-row')].map(r => [
          r.querySelector('.weak-name')?.textContent ?? '', r.querySelector('.weak-count')?.textContent ?? ''
        ]))"""
    )
    check("report_weak_types", weak.get("元音字母") == "2 题" and weak.get("趣味数学") == "1 题",
          json.dumps(weak, ensure_ascii=False))
    check("report_weak_sorted", list(weak.keys())[0] == "元音字母", json.dumps(list(weak.keys()), ensure_ascii=False))

    # —— 成长进度 ——
    growth = page.evaluate(
        """() => [...document.querySelectorAll('.growth-row')].map(r => ({
          name: r.querySelector('span')?.textContent ?? '',
          count: r.querySelector('.weak-count')?.textContent ?? '',
          width: r.querySelector('.weak-fill')?.style.width ?? ''
        }))"""
    )
    check("report_growth_rows", len(growth) == 2 and growth[0]["count"] == f"1/{len(READINGS)}"
          and growth[1]["count"] == f"2/{BADGE_TOTAL}", json.dumps(growth, ensure_ascii=False))

    # —— 成绩页加入口，且可来回跳转 ——
    nav(page, "scores")
    check("scores_page_report_entry", page.locator("[data-nav='report']").count() >= 1)
    nav(page, "report")
    page.wait_for_selector(".report-screen", timeout=10000)
    check("report_nav_back_home", True)

    # —— 空存档不报错 ——
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.evaluate(f"localStorage.removeItem({json.dumps(PROGRESS_KEY)})")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    nav(page, "report")
    page.wait_for_selector(".report-screen", timeout=10000)
    check("report_empty_save", page.locator(".trend-col").count() == 14
          and "错题本是空的" in (page.locator(".report-screen").text_content() or ""))
    check("report_console_errors", not console_errors, "; ".join(console_errors[:3]))

    browser.close()

report["failures"] = failures
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(1 if failures else 0)
