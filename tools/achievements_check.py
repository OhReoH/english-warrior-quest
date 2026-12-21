"""成就徽章 E2E：预置一个「差一题解锁」的存档，验证徽章网格、灰/亮状态与解锁 toast。

用法：python3 tools/achievements_check.py [base_url]
需要先有预览服务在跑（如 python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim）。
退出码 0 = 全部检查通过，1 = 有检查项失败。

关键点：启动时老数据里已达成的徽章只静默记录、不弹 toast；答对那道差一针的题之后
才应该弹「成就解锁」。这验证了幂等记录与提示时机。
"""
import json
import os
import re
import sys
from datetime import date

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
# 差 1 题解锁「百题斩」；bestLevel=9 让「闯关达人」在启动时被静默记录
SEEDED = {
    "level": 9,
    "bestLevel": 9,
    "totalCorrect": 99,
    "totalWrong": 30,
    "unlocked": ["hint"],
    "inventory": {"hint": 2, "shield": 0, "double": 0, "heal": 0, "translate": 0},
    "readArticles": ["hint"],
    "itemDay": date.today().isoformat(),
    "runs": [],
    "review": [],
    "daily": {},
    "achievements": []
}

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

    # 先注入存档再加载页面，启动时的静默记录才会作用在它身上
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.evaluate(
        f"localStorage.setItem({json.dumps(PROGRESS_KEY)}, {json.dumps(json.dumps(SEEDED))})"
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # —— 徽章网格 ——
    nav(page, "roles")
    page.wait_for_selector(".badge-grid", timeout=8000)
    badges = page.locator(".badge")
    count = badges.count()
    check("badge_grid_rendered", count >= 20, f"{count} 个徽章位")
    # 两行折叠：超出两行的徽章被 collapsed-hidden，展开按钮应可见
    hidden = page.evaluate("[...document.querySelectorAll('.badge.collapsed-hidden')].length")
    check("badge_collapse_hidden", hidden > 0, f"hidden={hidden}")
    page.locator("#badges-collapse").click()
    page.wait_for_timeout(400)
    hidden_after = page.evaluate("[...document.querySelectorAll('.badge.collapsed-hidden')].length")
    check("badge_collapse_expand", hidden_after == 0, f"after={hidden_after}")
    # 徽章图案：已解锁的徽章应各自使用专属 SVG（不是通用图标/挂锁）
    # 检查已解锁徽章的 SVG 描边集合彼此不同
    icon_shapes = page.evaluate(
        """() => [...document.querySelectorAll('.badge.unlocked .medal-ic svg')].map(
             svg => [...svg.querySelectorAll('path')].map(p => p.getAttribute('d')).join('|')
           )"""
    )
    check("badge_distinct_medal_art",
          len(icon_shapes) >= 1 and len(set(icon_shapes)) == len(icon_shapes),
          f"{len(set(icon_shapes))}/{len(icon_shapes)} 种不同图案")
    texts = [badges.nth(i).inner_text().replace("\n", " ") for i in range(count)]
    stage5 = next((t for t in texts if "闯关达人" in t), "")
    answer100 = next((t for t in texts if "百题斩" in t), "")
    slang = next((t for t in texts if "俚语大师" in t), "")
    check("badge_stage5_shown", bool(stage5), stage5)
    check("badge_answer100_progress", "99/100" in answer100, answer100)
    check("badge_new_slang_shown", bool(slang), slang)
    import re as _re
    header = page.locator("h2 .badge-count").last.inner_text()
    # 徽章解锁基数会随题库/阅读扩容变化，只校验「至少 1 枚已解锁」且总数合理
    m_before = _re.search(r"(\d+)/(\d+)", header)
    badge_before = int(m_before.group(1)) if m_before else -1
    check("badge_count_header", bool(m_before) and badge_before >= 1 and int(m_before.group(2)) >= 10, header)

    # 已解锁 vs 未解锁的样式差异（.unlocked 类 + 图标不是挂锁）
    stage5_cls = page.evaluate(
        """() => [...document.querySelectorAll('.badge')].find(b => b.textContent.includes('闯关达人'))?.className ?? ''"""
    )
    answer100_cls = page.evaluate(
        """() => [...document.querySelectorAll('.badge')].find(b => b.textContent.includes('百题斩'))?.className ?? ''"""
    )
    check("badge_stage5_unlocked_style", "unlocked" in stage5_cls, stage5_cls)
    check("badge_answer100_locked_style", "unlocked" not in answer100_cls, answer100_cls)
    locked_has_svg = page.evaluate(
        """() => { const b = [...document.querySelectorAll('.badge')].find(x => x.textContent.includes('百题斩'));
        return !!b && b.querySelectorAll('svg').length > 0; }"""
    )
    check("badge_locked_has_icon", bool(locked_has_svg))

    # 启动静默记录：stage5 应已写入 achievements，answer100 不应写入
    stored = page.evaluate(f"JSON.parse(localStorage.getItem({json.dumps(PROGRESS_KEY)}) || '{{}}').achievements ?? []")
    check("badge_silent_record_on_boot", "stage5" in stored and "answer100" not in stored, str(stored))
    check("badge_no_toast_on_boot", "成就解锁" not in (page.locator("#toast").text_content() or ""),
          page.locator("#toast").text_content() or "")

    # —— 答对一题 → 百题斩解锁并弹提示 ——
    nav(page, "home")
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
        "() => ({ p: document.querySelector('.question-label')?.textContent ?? '',"
        " o: [...document.querySelectorAll('[data-option]')].map(b => b.textContent.trim()) })"
    )
    idx = QMAP.get((info["p"], tuple(info["o"])))
    check("battle_question_found", idx is not None, info["p"][:40])
    if idx is not None:
        page.evaluate(f"document.querySelectorAll('[data-option]')[{idx}].click()")
        page.wait_for_timeout(700)
        toast_text = page.locator("#toast").text_content() or ""
        check("badge_unlock_toast", "百题斩" in toast_text, toast_text)
        stored2 = page.evaluate(f"JSON.parse(localStorage.getItem({json.dumps(PROGRESS_KEY)}) || '{{}}').achievements ?? []")
        check("badge_recorded_after_unlock", "answer100" in stored2, str(stored2))

        # 二次进入用户信息页：计数与状态应更新
        nav(page, "roles")
        page.wait_for_selector(".badge-grid", timeout=8000)
        header2 = page.locator("h2 .badge-count").last.inner_text()
        m_after = _re.search(r"(\d+)/(\d+)", header2)
        check("badge_count_after_unlock", bool(m_after) and int(m_after.group(1)) == badge_before + 1, header2)
        cls2 = page.evaluate(
            """() => [...document.querySelectorAll('.badge')].find(b => b.textContent.includes('百题斩'))?.className ?? ''"""
        )
        check("badge_answer100_now_unlocked", "unlocked" in cls2, cls2)

    check("badge_console_errors", not console_errors, "; ".join(console_errors[:3]))
    browser.close()

report["failures"] = failures
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(1 if failures else 0)
