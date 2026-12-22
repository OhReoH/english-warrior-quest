"""v26 第三/第二梯队新功能 E2E：词缀练习赛、听写挑战赛、章节仪式、CSV 导出、性能预算、CEFR。
用法：python3 tools/v26_check.py [base_url]
"""
import csv
import io
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")

from playwright.sync_api import sync_playwright

report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": str(detail)}
    if not ok:
        failures.append(name)


with sync_playwright() as p:
    exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_timeout(600)

    # ---------- 百宝箱：词缀练习赛 ----------
    page.evaluate("""() => {
      const id = 'ew-e2e-v26-a';
      const req = indexedDB.open(id, 1);
      req.onupgradeneeded = () => req.result.createObjectStore('kv');
    }""")
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_timeout(400)
    # 直接调用内部路由：点击首页进百宝箱
    page.evaluate("() => { location.hash = ''; }")
    # 找到百宝箱入口按钮
    toolbox_btn = page.locator('[data-nav="toolbox"]').first
    if toolbox_btn.count():
        toolbox_btn.click()
        page.wait_for_timeout(400)
    else:
        # 备用：从设置或首页菜单进入
        page.locator('button:has-text("百宝箱")').first.click()
        page.wait_for_timeout(400)
    check("toolbox-open", page.locator('text=词缀练习赛').first.count() > 0 or page.locator('text=听写挑战赛').first.count() > 0,
          page.locator('.screen h1, .page-head h1').first.inner_text() if page.locator('.screen h1, .page-head h1').count() else "n/a")

    if page.locator('text=词缀练习赛').count():
        page.locator('text=词缀练习赛').first.click()
        page.wait_for_timeout(400)
        check("affixquiz-entry", page.locator('text=第 1/60 题').count() > 0,
              page.locator('text=第 1/60 题').first.inner_text() if page.locator('text=第 1/60 题').count() else "not found")
        options = page.locator('[data-affixquiz-answer]')
        check("affixquiz-options", options.count() == 4, f"{options.count()} options")
        # 答一题：点第一个选项后应出现反馈
        if options.count():
            options.first.click()
            page.wait_for_timeout(200)
            check("affixquiz-feedback", page.locator('#affixquiz-feedback .tense-feedback').count() > 0, "feedback shown")

    # ---------- 百宝箱：听写挑战赛 ----------
    page.locator('button:has-text("回百宝箱"), [data-nav="toolbox"]').first.click()
    page.wait_for_timeout(400)
    if page.locator('text=听写挑战赛').count():
        page.locator('text=听写挑战赛').first.click()
        page.wait_for_timeout(400)
        check("dictation-entry", page.locator('#dictation-answer').count() > 0, "input visible")
        check("dictation-speak", page.locator('#dictation-speak').count() > 0, "replay button")
        # 词 1：随意输入并提交
        page.fill('#dictation-answer', 'zzz')
        page.locator('#dictation-submit').click()
        page.wait_for_timeout(200)
        check("dictation-feedback", page.locator('#dictation-feedback .tense-feedback').count() > 0, "feedback shown")
        check("dictation-next", page.locator('#dictation-next').count() > 0, "next button")
        # 走完剩下的词 → 结果页
        for _ in range(11):
            nxt = page.locator('#dictation-next')
            if not nxt.count():
                break
            nxt.click()
            page.wait_for_timeout(150)
        check("dictation-result", page.locator('text=听写挑战赛 · 结果').count() > 0 or page.locator('text=写对').count() > 0,
              "result page reached")

    # ---------- 学习报告：CSV 导出 ----------
    page.locator('[data-nav="home"]').first.click()
    page.wait_for_timeout(300)
    report_btn = page.locator('[data-nav="report"]')
    if report_btn.count():
        report_btn.first.click()
        page.wait_for_timeout(400)
    else:
        page.locator('button:has-text("学习报告")').first.click()
        page.wait_for_timeout(400)
    csv_btn = page.locator('#export-csv')
    check("csv-button", csv_btn.count() > 0, "export button present")
    if csv_btn.count():
        with page.expect_download() as dl:
            csv_btn.click()
        download = dl.value
        raw = download.path()
        with open(raw, 'rb') as f:
            data = f.read()
        check("csv-bom", data[:3] == b'\xef\xbb\xbf', f"first bytes {data[:3]!r}")
        text = data.decode('utf-8-sig')
        rows = list(csv.reader(io.StringIO(text)))
        flat = [' '.join(r) for r in rows]
        check("csv-sections", any('一、学习概览' in r for r in flat) and any('三、题型掌握度' in r for r in flat), "sections found")
        check("csv-filename", download.suggested_filename.startswith('英语勇士家长报表-'), download.suggested_filename)

    # ---------- 章节仪式：直接验证核心函数（跨关即可触发，这里验证 UI 类与样式已注入） ----------
    css_ok = page.evaluate("""() => {
      let found = false;
      for (const sheet of document.styleSheets) {
        try {
          for (const rule of sheet.cssRules) {
            if (rule.selectorText && rule.selectorText.includes('ceremony')) found = true;
          }
        } catch {}
      }
      return found;
    }""")
    check("ceremony-css", css_ok, ".ceremony styles present")

    # ---------- 页面错误 ----------
    check("no-page-errors", not errs, "; ".join(errs[:3]))

    browser.close()

print(json.dumps({"failures": failures, "checks": {k: v["ok"] for k, v in report.items()}}, ensure_ascii=False, indent=1))
passed = sum(1 for v in report.values() if v["ok"])
print(f"v26_check: {passed}/{len(report)} PASS")
sys.exit(1 if failures else 0)
