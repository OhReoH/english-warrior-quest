"""学习报告导出 E2E：验证分享图片按钮生成合法 PNG dataURL、尺寸正确、下载文件名正确。

用法：python3 tools/export_check.py [base_url]
打印模式依赖浏览器打印接口，E2E 只验证按钮存在且可点击（不真正弹出打印对话框）。
退出码 0 = 全部检查通过，1 = 有检查项失败。
"""
import json
import os
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4177"
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")

from playwright.sync_api import sync_playwright

report: dict = {}
failures: list = []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)}
    if not ok:
        failures.append(name)


with sync_playwright() as p:
    exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
    browser = p.chromium.launch(executable_path=exe) if os.path.exists(exe) else p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 420, "height": 860}, accept_downloads=True)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.locator("[data-nav='report']").first.click()
    page.wait_for_selector(".report-screen", timeout=10000)

    check("export_section", page.locator(".export-card").count() == 1)
    check("image_button", page.locator("#export-image").count() == 1)
    check("print_button", page.locator("#export-print").count() == 1)

    # 拦截 canvas.toDataURL，捕获生成的 PNG 数据以验证格式与尺寸
    page.add_init_script("""
    (() => {
      window.__lastDataUrl = '';
      const orig = HTMLCanvasElement.prototype.toDataURL;
      HTMLCanvasElement.prototype.toDataURL = function(...a) {
        const url = orig.apply(this, a);
        window.__lastDataUrl = url;
        return url;
      };
    })();
    """)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".home-screen", timeout=20000)
    page.locator("[data-nav='report']").first.click()
    page.wait_for_selector(".report-screen", timeout=10000)

    with page.expect_download() as dl_info:
        page.locator("#export-image").click()
    download = dl_info.value
    check("download_triggered", True)
    check("download_filename", download.suggested_filename.startswith("英语勇士学习报告-") and download.suggested_filename.endswith(".png"),
          download.suggested_filename)

    meta = page.evaluate("""() => {
      const u = window.__lastDataUrl || '';
      if (!u.startsWith('data:image/png;base64,')) return {ok:false, head:u.slice(0,40)};
      const bin = atob(u.split(',')[1]);
      // PNG IHDR: 宽高为大端 4 字节，位于 offset 16-23
      const w = (bin.charCodeAt(16)<<24) | (bin.charCodeAt(17)<<16) | (bin.charCodeAt(18)<<8) | bin.charCodeAt(19);
      const h = (bin.charCodeAt(20)<<24) | (bin.charCodeAt(21)<<16) | (bin.charCodeAt(22)<<8) | bin.charCodeAt(23);
      return {ok:true, w, h, bytes: bin.length, signature: bin.slice(1,4)};
    }""")
    check("png_dataurl", meta.get("ok", False), meta)
    check("png_dimensions", meta.get("w") == 750 and meta.get("h") == 1200, meta)
    check("png_nontrivial_size", meta.get("bytes", 0) > 5000, meta.get("bytes"))
    check("status_success", "图片已保存" in page.locator("#export-status").inner_text())
    check("no_page_errors", len(errs) == 0, errs[:3])

    # 打印按钮：验证 window.print 被调用（替换成计数函数，避免真弹对话框）
    page.evaluate("() => { window.__printCalls = 0; window.print = () => { window.__printCalls++; }; }")
    page.locator("#export-print").click()
    check("print_triggered", page.evaluate("() => window.__printCalls") == 1)

    ctx.close()
    browser.close()

print(json.dumps({"failures": failures, "checks": report}, ensure_ascii=False, indent=1))
print(f"\n通过 {len(report) - len(failures)}/{len(report)} 项")
sys.exit(1 if failures else 0)
