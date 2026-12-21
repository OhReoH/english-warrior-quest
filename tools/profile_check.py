"""多档案 E2E：设置页建档、切换、数据隔离、重命名、删除的真实浏览器流程自检。

用法：python3 tools/profile_check.py [base_url]
需要先有预览服务在跑（如 python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim）。
退出码 0 = 全部检查通过，1 = 有检查项失败。

全程走 UI 点击与 window.prompt/confirm 的页内替身，不直接调 store API，
验证的是玩家实际操作路径。答题按 src/core/questions.json 反查正确选项，
与 mobile_check.py 同一套方法。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")  # 沙箱代理会劫持 127.0.0.1

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

# (prompt, 选项元组) → 正确索引（与 mobile_check.py 相同）
QMAP = {}
with open(os.path.join(HERE, "..", "src", "core", "questions.json"), encoding="utf-8") as fh:
    for _items in json.load(fh).values():
        for _q in _items:
            if isinstance(_q.get("options"), list) and isinstance(_q.get("answer"), int):
                QMAP[(_q["prompt"], tuple(_q["options"]))] = _q["answer"]
                bare = _q["prompt"].replace("🔊", "").strip()
                QMAP.setdefault((bare, tuple(_q["options"])), _q["answer"])

report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)}
    if not ok:
        failures.append(name)


def nav(page, target):
    page.locator(f"[data-nav='{target}']").first.click()
    page.wait_for_timeout(350)


def show_question(page):
    """点「出题」并等选项出现。"""
    for attempt in range(3):
        try:
            page.evaluate("document.querySelector('#attack-btn')?.click()")
            page.wait_for_selector("[data-option]", state="attached", timeout=20000)
            page.wait_for_timeout(200)
            return True
        except Exception:
            page.wait_for_timeout(2500)
    return False


def answer_one_correct(page):
    """在当前战斗页按题库反查正确选项点一次，返回是否成功。"""
    if not show_question(page):
        return False
    info = page.evaluate(
        "() => ({ p: document.querySelector('.question-label')?.textContent ?? '',"
        " o: [...document.querySelectorAll('[data-option]')].map(b => b.textContent.trim()) })"
    )
    idx = QMAP.get((info["p"], tuple(info["o"])))
    if idx is None:
        return False
    page.evaluate(f"document.querySelectorAll('[data-option]')[{idx}].click()")
    page.wait_for_timeout(500)
    return True


def start_battle_and_answer(page, storage_key):
    """从主页进战斗、正确答一题，返回 (是否成功, 作答前, 作答后) 的 localStorage 值。"""
    nav(page, "home")
    nav(page, "battle")
    # 与 mobile_check 相同：先等模型/贴图预取行结束，题目才会出现
    try:
        page.wait_for_function(
            "() => { const r = document.querySelector('#load-row'); return !r || r.classList.contains('hidden'); }",
            timeout=60000,
        )
    except Exception:
        pass
    page.wait_for_selector("#attack-btn", timeout=20000)
    before = page.evaluate(f"localStorage.getItem({json.dumps(storage_key)})")
    ok = answer_one_correct(page)
    after = page.evaluate(f"localStorage.getItem({json.dumps(storage_key)})")
    return ok, before, after


with sync_playwright() as p:
    exe = os.path.expanduser(
        "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
        "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
    )
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    page = browser.new_page(viewport={"width": 900, "height": 800})
    console_errors = []
    # 本地测试服务器 + Service Worker 并发时，浏览器会记录 ERR_CONNECTION_RESET 资源噪音；禁用 SW 后为零，非应用错误
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" and "ERR_CONNECTION_RESET" not in m.text else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)))

    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen, .tabbar", timeout=20000)

    # —— 设置页档案区 ——
    nav(page, "settings")
    page.wait_for_selector(".profiles-card", timeout=8000)
    check("settings_profiles_card", page.locator(".profile-item").count() == 1)
    check("profile_active_default", "玩家 1" in page.locator(".profile-item.active").inner_text())
    check("profile_add_button", page.locator("#profile-add").count() == 1)
    check("profile_single_no_delete", page.locator("[data-profile-delete]").count() == 0, "单档案时不出删除按钮")

    # —— 新建档案（prompt 替身返回名字）——
    page.once("dialog", lambda d: d.accept("二宝测试"))
    page.click("#profile-add")
    page.wait_for_timeout(600)
    names = page.locator(".profile-name").all_inner_texts()
    check("profile_created", any("二宝测试" in n for n in names), str(names))
    check("profile_new_active", "二宝测试" in page.locator(".profile-item.active").inner_text())
    toast_text = page.locator("#toast").text_content() or ""
    check("profile_switch_toast", "二宝测试" in toast_text, toast_text)
    check("profile_two_delete_buttons", page.locator("[data-profile-delete]").count() == 2)

    # —— 新档案是干净的：用户信息页昵称默认、无进度 ——
    nav(page, "roles")  # 用户信息页
    page.wait_for_selector("#nick-input", timeout=8000)
    nick = page.input_value("#nick-input")
    check("profile_isolated_new_user", nick == "小玩家", nick)
    saved_p2_before = page.evaluate("localStorage.getItem('english_warrior_progress_v1#p2')")

    # —— 在新档案答对一题 → 写入 #p2 key ——
    ok2, before2, after2 = start_battle_and_answer(page, "english_warrior_progress_v1#p2")
    check("profile_p2_answer_ok", ok2)
    check("profile_p2_progress_saved", after2 is not None and '"totalCorrect":1' in after2.replace(" ", ""),
          (after2 or "null")[:100])

    # —— 切回 default：存档应为空（本会话从未在 default 答过题）——
    nav(page, "settings")
    page.wait_for_selector(".profiles-card", timeout=8000)
    page.locator("[data-profile-switch='default']").click()
    page.wait_for_timeout(600)
    active_now = page.evaluate("JSON.parse(localStorage.getItem('english_warrior_profiles_v1') || '{}').active")
    check("profile_switch_back", active_now == "default", str(active_now))
    base_saved = page.evaluate("localStorage.getItem('english_warrior_progress_v1')")
    check("profile_isolated_default", base_saved is None, (base_saved or "null")[:100])

    # —— default 答对一题 → 写旧 key；p2 存档不受影响 ——
    ok1, before1, after1 = start_battle_and_answer(page, "english_warrior_progress_v1")
    check("profile_default_answer_ok", ok1)
    check("profile_default_progress_saved", after1 is not None and '"totalCorrect":1' in after1.replace(" ", ""))
    p2_after = page.evaluate("localStorage.getItem('english_warrior_progress_v1#p2')")
    check("profile_no_cross_write", p2_after == after2, "p2 存档应与 default 答题前完全一致")

    # —— 重命名 p2（prompt 替身）——
    nav(page, "settings")
    page.wait_for_selector(".profiles-card", timeout=8000)
    page.once("dialog", lambda d: d.accept("改名后的档案"))
    page.locator("[data-profile-rename]").nth(1).click()
    page.wait_for_timeout(600)
    names2 = page.locator(".profile-name").all_inner_texts()
    check("profile_renamed", any("改名后的档案" in n for n in names2), str(names2))

    # —— 删除 p2（confirm 替身）——
    page.once("dialog", lambda d: d.accept())
    page.locator("[data-profile-delete]").nth(1).click()
    page.wait_for_timeout(600)
    check("profile_deleted", page.locator(".profile-item").count() == 1, f"剩余 {page.locator('.profile-item').count()}")
    p2_gone = page.evaluate("localStorage.getItem('english_warrior_progress_v1#p2')")
    check("profile_data_removed", p2_gone is None, str(p2_gone))
    check("profile_single_no_delete_after", page.locator("[data-profile-delete]").count() == 0)
    # default 数据未被牵连
    base_after = page.evaluate("localStorage.getItem('english_warrior_progress_v1')")
    check("profile_keep_default_data", base_after == after1)

    check("profile_console_errors", not console_errors, "; ".join(console_errors[:3]))
    browser.close()

report["failures"] = failures
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(1 if failures else 0)
