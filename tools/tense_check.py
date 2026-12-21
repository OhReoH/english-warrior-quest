"""时态题穿插 E2E：验证第 24 关不出时态题、第 25 关起会穿插。

用法：python3 tools/tense_check.py [base_url]
需要先有预览服务（如 python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim）。
"""
import json
import os
import pathlib
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
HERE = pathlib.Path(__file__).resolve().parent

with open(HERE.parent / "src" / "core" / "questions.json", encoding="utf-8") as fh:
    BANK = json.load(fh)
TENSE_PROMPTS = {q["prompt"] for q in BANK["tense"]}
# 用 (题干, 选项集合) 定位正确答案，E2E 里全答对以免中途失败结算
ANSWER_BY_TEXT = {}
for _items in BANK.values():
    for _q in _items:
        ANSWER_BY_TEXT.setdefault(
            (_q["prompt"], tuple(_q["options"])), _q["answer"]
        )

PROGRESS_KEY = "english_warrior_progress_v1"
report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": str(detail)}
    if not ok:
        failures.append(name)


def seed_and_battle(page, level, rounds):
    """注入指定关卡存档，连续抽 rounds 题，返回题目 id 列表。"""
    page.evaluate(
        """({key, level}) => {
          localStorage.setItem(key, JSON.stringify({
            level: level, bestLevel: level, totalCorrect: 100, totalWrong: 20,
            unlocked: [], inventory: {hint:0, shield:0, double:0, heal:0, translate:0},
            itemDay: new Date().toISOString().slice(0,10),
            readArticles: [], runs: [], review: [], daily: {}, achievements: [], dailyTasks: {}
          }));
        }""",
        {"key": PROGRESS_KEY, "level": level},
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.locator("[data-nav='battle']").first.click()
    page.wait_for_timeout(500)
    hits = 0
    for _ in range(rounds):
        # 结算面板出现则重新进入战斗继续抽样
        if page.locator("#attack-btn").count() == 0 or page.locator("#next-level").count() > 0:
            page.goto(BASE, wait_until="domcontentloaded")
            page.wait_for_selector(".home-screen", timeout=20000)
            page.locator("[data-nav='battle']").first.click()
            page.wait_for_timeout(500)
        if page.locator("#attack-btn").count() > 0 and page.locator("#question-area [data-option]").count() == 0:
            page.locator("#attack-btn").click()
        try:
            page.wait_for_selector("#question-area [data-option]:not([disabled])", timeout=5000)
        except Exception:
            continue
        prompt = page.locator("#question-area .question-label").inner_text().strip()
        options = [o.strip() for o in page.locator("#question-area [data-option]").all_inner_texts()]
        if prompt in TENSE_PROMPTS:
            hits += 1
        answer = next(
            (idx for (p, opts), idx in ANSWER_BY_TEXT.items()
             if p == prompt and list(opts) == options),
            0,
        )
        page.locator(f"#question-area [data-option='{answer}']").click()
        page.wait_for_timeout(1100)
    return hits


from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    exe = os.path.expanduser(
        "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
        "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
    )
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    page = browser.new_page(viewport={"width": 900, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    check("tense_bank_120", len(BANK["tense"]) == 120, f"{len(BANK.get('tense', []))} 题")

    # 第 24 关：综合池不应出现时态题
    hits24 = seed_and_battle(page, 24, 15)
    check("level24_no_tense", hits24 == 0, f"hits={hits24}")

    # 第 25 关：30 次抽样应至少出现 1 道时态题（20% 概率下 0.8^30≈0.1%，避免概率性误报）
    hits25 = seed_and_battle(page, 25, 30)
    check("level25_has_tense", hits25 >= 1, f"hits={hits25}")

    check("no_console_errors", not errors, "; ".join(errors[:3]))
    browser.close()

report["failures"] = failures
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(1 if failures else 0)
