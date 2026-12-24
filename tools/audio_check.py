"""音频 E2E：验证背景音开关、战斗降音量、语音播放静音三档行为。

背景：iOS Safari 的 HTMLMediaElement.volume 为只读属性，只设 volume=0 无法静音，
因此分级音量走 Web Audio GainNode（setTargetAtTime），总开关关闭走 pause()。
本脚本对二者打桩捕获调用，验证：
  1. 关闭开关 → BGM pause()；状态持久化
  2. 进入战斗 → BGM 增益降到 0.12；离开战斗 → 恢复 0.35
  3. 听力题音频播放 → BGM 增益降到 0（关闭）；重听亦如此

用法：python3 tools/audio_check.py [base_url]
退出码 0 = 全部检查通过，1 = 有检查项失败。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

# 记录 pause 调用与 BGM 增益目标值
HOOK = """
(() => {
  window.__pauseLog = [];
  window.__gains = [];
  const pause = HTMLMediaElement.prototype.pause;
  HTMLMediaElement.prototype.pause = function () {
    window.__pauseLog.push(this.src || '(no-src)');
    return pause.call(this);
  };
  const setTarget = AudioParam.prototype.setTargetAtTime;
  AudioParam.prototype.setTargetAtTime = function (target, start, tc) {
    window.__gains.push(target);
    return setTarget.call(this, target, start, tc);
  };
})();
"""

# 第 3 关=听音辨字母（题目带音频），用种子直接跳到该关
SEED_LEVEL_3 = json.dumps({
    "level": 3, "bestLevel": 3, "totalCorrect": 10, "totalWrong": 2,
    "unlocked": [], "inventory": {"hint": 0, "shield": 0, "double": 0, "heal": 0, "translate": 0},
    "readArticles": [], "runs": [], "review": [], "daily": {},
    "achievements": [], "dailyTasks": {}, "itemDay": "2026-12-19",
})

report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)}
    if not ok:
        failures.append(name)


with sync_playwright() as p:
    exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 420, "height": 860})
    ctx.add_init_script(HOOK)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    # 首次手势解锁音频图
    page.mouse.click(210, 400)
    page.wait_for_timeout(200)

    # ---- 1. 开关行为（音频三通道拆分：音乐/音效/朗读）----
    page.locator("[data-nav='settings']").first.click()
    page.wait_for_timeout(300)
    btn = page.locator("[data-toggle='soundMusic']")
    check("sound_toggle_exists", btn.count() == 1)
    check("sound_initially_on", btn.get_attribute("aria-pressed") == "true",
          btn.get_attribute("aria-pressed"))
    check("sfx_toggle_exists", page.locator("[data-toggle='soundSfx']").count() == 1)
    check("tts_toggle_exists", page.locator("[data-toggle='soundTts']").count() == 1)

    page.evaluate("window.__pauseLog = []")
    btn.click()
    page.wait_for_timeout(250)
    pauses = page.evaluate("window.__pauseLog")
    check("sound_off_pauses_audio", any("bgm.m4a" in s for s in pauses), json.dumps(pauses))
    btn = page.locator("[data-toggle='soundMusic']")
    check("sound_off_state", btn.get_attribute("aria-pressed") == "false",
          btn.get_attribute("aria-pressed"))
    stored = page.evaluate("JSON.parse(localStorage.getItem('english_warrior_user_v1') || '{}').soundMusic")
    check("sound_off_persisted", stored is False, str(stored))

    btn.click()
    page.wait_for_timeout(250)
    btn = page.locator("[data-toggle='soundMusic']")
    check("sound_on_state", btn.get_attribute("aria-pressed") == "true",
          btn.get_attribute("aria-pressed"))
    stored = page.evaluate("JSON.parse(localStorage.getItem('english_warrior_user_v1') || '{}').soundMusic")
    check("sound_on_persisted", stored is True, str(stored))

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.locator("[data-nav='settings']").first.click()
    page.wait_for_timeout(300)
    check("sound_survives_reload",
          page.locator("[data-toggle='soundMusic']").get_attribute("aria-pressed") == "true")

    # ---- 2. 战斗降音量 / 语音静音 ----
    page.evaluate("(s) => localStorage.setItem('english_warrior_progress_v1', s)", SEED_LEVEL_3)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.mouse.click(210, 400)
    page.wait_for_timeout(200)

    page.evaluate("window.__gains = []")
    page.locator("[data-nav='battle']").first.click()
    page.wait_for_timeout(400)
    gains = page.evaluate("window.__gains")
    check("battle_lowers_bgm", 0.12 in gains, json.dumps(gains))

    page.evaluate("window.__gains = []")
    page.locator("#attack-btn").click()
    page.wait_for_timeout(250)
    gains = page.evaluate("window.__gains")
    check("voice_mutes_bgm", 0 in gains, json.dumps(gains))
    check("replay_button_present", page.locator("#replay-audio").count() == 1)

    page.evaluate("window.__gains = []")
    page.locator("#replay-audio").click()
    page.wait_for_timeout(250)
    gains = page.evaluate("window.__gains")
    check("replay_mutes_bgm", 0 in gains, json.dumps(gains))

    page.evaluate("window.__gains = []")
    page.locator("[data-nav='home']").first.click()
    page.wait_for_timeout(300)
    gains = page.evaluate("window.__gains")
    check("leave_battle_restores_bgm", 0.35 in gains, json.dumps(gains))

    check("no_page_errors", not errs, json.dumps(errs, ensure_ascii=False))
    browser.close()

passed = sum(1 for r in report.values() if r["ok"])
print(f"[{passed}/{len(report)}] checks passed")
for name, r in report.items():
    if not r["ok"]:
        print(f"FAIL {name} {r['detail']}")
if failures:
    print("FAILURES:", json.dumps(failures))
    sys.exit(1)
print("ALL PASS")
