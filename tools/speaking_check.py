"""口语跟读 E2E：验证入口、句子渲染、识别打分 UI、失败降级到录音自评、换句与移动端布局。

用法：python3 tools/speaking_check.py [base_url]
需要先有预览服务在跑（如 python3 -m http.server 4177 --bind 127.0.0.1 --directory dist-slim）。
真实麦克风与在线识别无法在无头浏览器验证，因此注入一个可控的假 SpeechRecognition：
  window.__srTranscript  下一次 start() 返回的识别文本
  window.__srError       若设置则为 onerror.error（如 'network'），模拟识别失败
退出码 0 = 全部检查通过，1 = 有检查项失败。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "..", "src", "core", "speakingSentences.json"), encoding="utf-8") as fh:
    SENTENCES = json.load(fh)
TEXTS = {s["text"] for s in SENTENCES}

# 在页面脚本最前面注入可控的假语音识别器
FAKE_SR = """
(() => {
  window.__srTranscript = '';
  window.__srError = '';
  class FakeSR {
    constructor() { this.lang=''; this.interimResults=false; this.maxAlternatives=1;
                    this.onresult=null; this.onerror=null; this.onend=null; }
    start() {
      setTimeout(() => {
        if (window.__srError) { if (this.onerror) this.onerror({error: window.__srError}); }
        else {
          const t = window.__srTranscript;
          if (this.onresult) this.onresult({results: [[{transcript: t}]]});
        }
        if (this.onend) this.onend();
      }, 60);
    }
    stop() { if (this.onend) this.onend(); }
  }
  window.SpeechRecognition = FakeSR;
})();
"""

report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)}
    if not ok:
        failures.append(name)


def nav(page, target):
    page.locator(f"[data-nav='{target}']").first.click()
    page.wait_for_timeout(300)


with sync_playwright() as p:
    exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 420, "height": 860})
    ctx.add_init_script(FAKE_SR)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)

    # 1. 首页入口
    entry = page.locator("[data-nav='speaking']")
    check("home_speaking_entry", entry.count() >= 1)

    nav(page, "speaking")
    page.wait_for_selector(".speaking-screen", timeout=10000)
    check("speaking_screen_rendered", page.locator(".speaking-screen").count() == 1)

    # 2. 句子渲染（文本来自句子库）
    first_text = page.locator("#speak-text").inner_text().strip()
    check("sentence_from_library", first_text in TEXTS, first_text)
    check("sentence_font_readable", page.evaluate(
        "() => parseFloat(getComputedStyle(document.querySelector('#speak-text')).fontSize) >= 20"))

    # 3. 关键按钮
    for sel, name in (("#speak-play", "play_standard"), ("#speak-start", "start_button"), ("#speak-next", "next_button")):
        check(name, page.locator(sel).count() == 1)
    check("initial_status", "听标准音" in page.locator("#speak-status").inner_text())

    # 4. 识别成功 → 高分 3 星（把当前句子原文当作识别结果）
    page.evaluate("(t) => { window.__srTranscript = t; window.__srError = ''; }", first_text)
    page.locator("#speak-start").click()
    page.wait_for_selector("#speak-result:not([hidden])", timeout=5000)
    result_text = page.locator("#speak-result").inner_text()
    check("recognition_shows_score", "100" in result_text and "★★★" in result_text, result_text[:80])
    check("recognition_full_marks", "漏读" not in result_text and "多读" not in result_text)

    # 5. 部分识别 → 显示漏读词
    page.evaluate("(t) => { window.__srTranscript = t.split(' ').slice(0,2).join(' '); window.__srError = ''; }", first_text)
    page.locator("#speak-start").click()
    page.wait_for_timeout(300)
    result_text = page.locator("#speak-result").inner_text()
    check("partial_shows_missed", "漏读" in result_text, result_text[:80])
    check("partial_not_100", "100 分" not in result_text)

    # 6. 识别失败 → 切换到录音自评按钮
    page.evaluate("() => { window.__srError = 'network'; }")
    page.locator("#speak-start").click()
    page.wait_for_timeout(300)
    check("fallback_to_record_mode", "录音自评" in page.locator("#speak-start").inner_text())
    check("fallback_status_mentions_network", "录音自评" in page.locator("#speak-status").inner_text())

    # 7. 换句 → 文本变化、计数更新、结果清空
    prev = page.locator("#speak-text").inner_text().strip()
    page.locator("#speak-next").click()
    page.wait_for_timeout(200)
    new_text = page.locator("#speak-text").inner_text().strip()
    check("next_changes_sentence", new_text != prev and new_text in TEXTS, new_text)
    check("next_refreshes_count", "句" in page.locator("#speak-count").inner_text())
    check("next_clears_result", page.locator("#speak-result").get_attribute("hidden") is not None)

    # 8. 返回首页
    nav(page, "home")
    check("back_to_home", page.locator(".home-screen").count() == 1)

    # 9. 无 JS 异常
    check("no_page_errors", len(errs) == 0, errs[:3])

    # 10. 移动端布局：每档宽度独立 context（viewport 只在 context 级生效）
    for vw in (360, 390, 420, 760):
        lctx = browser.new_context(viewport={"width": vw, "height": 860})
        lctx.add_init_script(FAKE_SR)
        pg = lctx.new_page()
        pg.goto(BASE, wait_until="domcontentloaded")
        pg.wait_for_selector(".home-screen", timeout=20000)
        nav(pg, "speaking")
        pg.wait_for_selector(".speaking-screen", timeout=10000)
        m = pg.evaluate("""() => { const d=document.documentElement;
            return {cw:d.clientWidth, sw:d.scrollWidth,
                    btns:[...document.querySelectorAll('.speak-actions .btn')].map(b=>Math.round(b.getBoundingClientRect().height))}; }""")
        check(f"layout_no_hscroll_{vw}", m["sw"] <= m["cw"], m)
        check(f"layout_touch_targets_{vw}", all(h >= 40 for h in m["btns"]) if m["btns"] else True, m["btns"])
        lctx.close()
    ctx.close()
    browser.close()

print(json.dumps({"failures": failures, "checks": report}, ensure_ascii=False, indent=1))
print(f"\n通过 {len(report) - len(failures)}/{len(report)} 项")
sys.exit(1 if failures else 0)
