"""每日任务 E2E：验证首页「今日任务」卡片、领取发道具、领取幂等与跨天重置。

用法：python3 tools/dailytasks_check.py [base_url]
需要先有预览服务在跑（如 python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim）。
退出码 0 = 全部检查通过，1 = 有检查项失败。

关键路径：
1. 注入「今日已答对 8 题、复习 5 道、读了 1 篇」的存档 → 首页三项都显示「领 X」按钮；
2. 点领取 → 活力药水 +1、toast、按钮变「已领取」；刷新后仍是已领取（幂等持久化）；
3. 换新档：三项显示 0/8、0/5、0/1 且没有领取按钮；答对一题回首页 → 变 1/8。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")  # 沙箱代理会劫持 127.0.0.1

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

QMAP = {}
with open(os.path.join(HERE, "..", "src", "core", "questions.json"), encoding="utf-8") as fh:
    for _items in json.load(fh).values():
        for _q in _items:
            if isinstance(_q.get("options"), list) and isinstance(_q.get("answer"), int):
                QMAP[(_q["prompt"], tuple(_q["options"]))] = _q["answer"]
                bare = _q["prompt"].replace("🔊", "").strip()
                QMAP.setdefault((bare, tuple(_q["options"])), _q["answer"])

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


def seed(page, daily, daily_tasks=None, inventory=None):
    payload = {
        "daily": daily,
        "dailyTasks": daily_tasks or {},
        "inventory": inventory or {"hint": 1, "shield": 0, "double": 0, "heal": 1, "translate": 0},
    }
    page.evaluate(
        """(payload) => {
          const d = new Date();
          const key = `${d.getFullYear()}-${`${d.getMonth()+1}`.padStart(2,'0')}-${`${d.getDate()}`.padStart(2,'0')}`;
          const data = {
            level: 3, bestLevel: 3, totalCorrect: 40, totalWrong: 10,
            unlocked: ['hint'],
            inventory: payload.inventory,
            readArticles: ['hint'], runs: [], review: [],
            itemDay: key,
            daily: { [key]: payload.daily },
            achievements: [],
            dailyTasks: payload.dailyTasks
          };
          localStorage.setItem(%s, JSON.stringify(data));
        }""" % json.dumps(PROGRESS_KEY),
        payload,
    )


def daily_item(page, name):
    return page.evaluate(
        """(name) => { const el = [...document.querySelectorAll('.daily-item')].find(x => x.textContent.includes(name));
        if (!el) return null;
        return { cls: el.className, text: el.textContent.replace(/\\s+/g, ' ').trim(),
                 hasClaim: !!el.querySelector('[data-claim]') }; }""",
        name,
    )


def answer_one_correct(page):
    nav(page, "battle")
    page.wait_for_selector("#attack-btn", timeout=20000)
    try:
        page.wait_for_function(
            "() => { const r = document.querySelector('#load-row'); return !r || r.classList.contains('hidden'); }",
            timeout=60000,
        )
    except Exception:
        pass
    for attempt in range(3):
        try:
            page.evaluate("document.querySelector('#attack-btn')?.click()")
            page.wait_for_selector("[data-option]", state="attached", timeout=20000)
            break
        except Exception:
            page.wait_for_timeout(2500)
    info = page.evaluate(
        "() => ({ p: (document.querySelector('.question-label')?.textContent ?? '').replace(/\\s+/g, ' ').trim(),"
        " o: [...document.querySelectorAll('[data-option]')].map(b => b.textContent.trim()) })"
    )
    idx = QMAP.get((info["p"], tuple(info["o"])))
    if idx is None:
        return False
    page.evaluate(f"document.querySelectorAll('[data-option]')[{idx}].click()")
    page.wait_for_timeout(900)
    return True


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

    # —— 场景 A：三项全部完成 ——
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    seed(page, {"answered": 14, "correct": 8, "review": 5, "read": 1})
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".daily-card", timeout=20000)

    items = {name: daily_item(page, name) for name in ("答对 8 题", "复习 5 道错题", "读 1 篇短文")}
    check("daily_card_three_items", all(v is not None for v in items.values()), json.dumps(items, ensure_ascii=False))
    check("daily_all_ready_buttons", all(v["hasClaim"] for v in items.values()), json.dumps(items, ensure_ascii=False))
    check("daily_ready_style", all("ready" in v["cls"] for v in items.values()), json.dumps({k: v["cls"] for k, v in items.items()}))

    # 点领取「答对 8 题」→ 活力药水 +1
    heal_before = page.evaluate(f"JSON.parse(localStorage.getItem({json.dumps(PROGRESS_KEY)})).inventory.heal")
    page.evaluate("""() => { const el = [...document.querySelectorAll('[data-claim]')].find(b => b.textContent.includes('活力药水')); el && el.click(); }""")
    page.wait_for_timeout(600)
    heal_after = page.evaluate(f"JSON.parse(localStorage.getItem({json.dumps(PROGRESS_KEY)})).inventory.heal")
    check("daily_claim_grants_item", heal_after == heal_before + 1, f"{heal_before} -> {heal_after}")
    toast_text = page.locator("#toast").text_content() or ""
    check("daily_claim_toast", "活力药水" in toast_text, toast_text)

    item_after = daily_item(page, "答对 8 题")
    check("daily_claimed_label", item_after is not None and "已领取" in item_after["text"] and not item_after["hasClaim"],
          json.dumps(item_after, ensure_ascii=False))
    check("daily_claimed_style", item_after is not None and "claimed" in item_after["cls"], item_after["cls"] if item_after else "")

    claims = page.evaluate(f"JSON.parse(localStorage.getItem({json.dumps(PROGRESS_KEY)})).dailyTasks")
    check("daily_claim_persisted", list(claims.values())[0] == ["answer8"], json.dumps(claims))

    # 刷新后仍是已领取（幂等，不会重新出按钮）
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".daily-card", timeout=20000)
    item_reload = daily_item(page, "答对 8 题")
    check("daily_claim_idempotent_reload", item_reload is not None and "已领取" in item_reload["text"] and not item_reload["hasClaim"],
          json.dumps(item_reload, ensure_ascii=False))
    heal_reload = page.evaluate(f"JSON.parse(localStorage.getItem({json.dumps(PROGRESS_KEY)})).inventory.heal")
    check("daily_no_double_grant", heal_reload == heal_after, f"{heal_after} -> {heal_reload}")

    # —— 场景 B：全新一天，未完成 → 进度计数、无按钮 ——
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    seed(page, {"answered": 0, "correct": 0, "review": 0, "read": 0})
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".daily-card", timeout=20000)
    fresh = {name: daily_item(page, name) for name in ("答对 8 题", "复习 5 道错题", "读 1 篇短文")}
    check("daily_fresh_progress", fresh["答对 8 题"]["text"].count("0/8") > 0
          and fresh["复习 5 道错题"]["text"].count("0/5") > 0
          and fresh["读 1 篇短文"]["text"].count("0/1") > 0, json.dumps(fresh, ensure_ascii=False))
    check("daily_fresh_no_buttons", not any(v["hasClaim"] for v in fresh.values()), json.dumps(fresh, ensure_ascii=False))

    # 答对一题回首页 → 答对任务变 1/8
    ok = answer_one_correct(page)
    check("daily_battle_answered", ok)
    if ok:
        nav(page, "home")
        page.wait_for_selector(".daily-card", timeout=20000)
        after_one = daily_item(page, "答对 8 题")
        check("daily_progress_updates", after_one is not None and "1/8" in after_one["text"], json.dumps(after_one, ensure_ascii=False))

    check("daily_console_errors", not console_errors, "; ".join(console_errors[:3]))
    browser.close()

report["failures"] = failures
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(1 if failures else 0)
