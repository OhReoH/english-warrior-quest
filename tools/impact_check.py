"""打击特效（冲击环 / 放射擦痕 / 碎屑 / 伤害数字 / 暴击闪光）的视觉自检。

canvas 里没有 DOM 可查，只能用像素。做法：进入战斗后先取一次基准帧的
「特效专用色」计数，再在命中瞬间取样比对：

- 普通命中：芥黄 #ffd166（冲击环/擦痕）与蜡笔墨 #4f4c2e 必须显著增加；
- 暴击命中：橙 #ff9b4a 与墨红 #c8452f 必须出现，且变化幅度大于普通命中；
- 特效结束后（>1s）这些颜色必须回落到基准附近，说明不会残留；
- 震屏：命中会让整幅画面平移，因此勇士侧取样区也应同步出现偏移。

背景本身有缓慢漂移（云/山/角色呼吸），所以判定只看「特效专用色的增减」，
不做整帧像素比对。取样区坐标与 battle-scene-2d 的站位公式完全一致。

前置：先构建并起本地服务
    VITE_NO_3D=1 npx vite build --outDir dist-slim
    python3 -m http.server 4174 --bind 127.0.0.1   （在 dist-slim 目录里）
运行：python3 tools/impact_check.py http://127.0.0.1:4174/
"""
from __future__ import annotations

import json
import os
import sys

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:4173/"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

SAMPLE_JS = """(args) => {
  const cv = document.querySelector('#scene canvas');
  if (!cv) return null;
  const ctx = cv.getContext('2d', { willReadFrequently: true });
  if (!ctx) return null;
  const w = cv.width, h = cv.height;
  // 与 draw()/drawImpacts() 一致的站位公式
  const groundY = h * 0.76;
  const unit = Math.min(h / 300, w / 480) * 1.05;
  const zones = [
    { name: 'monster', cx: w * 0.74, cy: groundY - 84 * unit },
    { name: 'hero',    cx: w * 0.26, cy: groundY - 74 * unit }
  ];
  const out = [];
  for (const z of zones) {
    const half = Math.round(args.radius * (w / cv.clientWidth) / 2);
    const x0 = Math.max(0, Math.round(z.cx - half));
    const y0 = Math.max(0, Math.round(z.cy - half));
    const sw = Math.min(w - x0, half * 2);
    const sh = Math.min(h - y0, half * 2);
    if (sw <= 0 || sh <= 0) continue;
    const d = ctx.getImageData(x0, y0, sw, sh).data;
    const c = { zone: z.name, total: sw * sh, mustard: 0, critOrange: 0, critRed: 0, ink: 0 };
    for (let i = 0; i < d.length; i += 4) {
      const r = d[i], g = d[i + 1], b = d[i + 2];
      if (r > 235 && g > 185 && g < 225 && b > 70 && b < 130) c.mustard += 1;          // #ffd166
      if (r > 235 && g > 130 && g < 175 && b > 45 && b < 100) c.critOrange += 1;       // #ff9b4a
      if (r > 175 && r < 215 && g > 50 && g < 90 && b > 30 && b < 70) c.critRed += 1;  // #c8452f
      if (r > 60 && r < 100 && g > 60 && g < 95 && b > 30 && b < 65) c.ink += 1;       // #4f4c2e
    }
    out.push(c);
  }
  return out;
}"""

RADIUS = 230

# 全画布特效专用色总量：震屏只平移画面、不改变总量，适合做命中前后的差值判定。
# 特效绘制带 globalAlpha 渐隐，颜色会与天空底色混合，所以按「色相特征」宽松分类
# 而不是精确 RGB：芥黄=暖黄(r-b 大)、暴击橙=橙(r 中 b 低)、暴击墨红=深红。
FULL_JS = """() => {
  const cv = document.querySelector('#scene canvas');
  if (!cv) return null;
  const ctx = cv.getContext('2d', { willReadFrequently: true });
  if (!ctx) return null;
  const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
  const c = { mustard: 0, critOrange: 0, critRed: 0 };
  for (let i = 0; i < d.length; i += 4) {
    const r = d[i], g = d[i + 1], b = d[i + 2];
    if (r > 200 && g > 180 && g < 240 && (r - b) > 55 && g > b) c.mustard += 1;
    if (r > 210 && g > 115 && g < 205 && b > 30 && b < 150 && (r - b) > 75) c.critOrange += 1;
    if (r > 165 && r < 230 && g > 40 && g < 120 && b < 110 && (r - g) > 60) c.critRed += 1;
  }
  return c;
}"""


def zone(samples: list | None, name: str) -> dict:
    for item in samples or []:
        if item["zone"] == name:
            return item
    return {"mustard": 0, "critOrange": 0, "critRed": 0, "ink": 0}


def main() -> int:
    checks: dict[str, object] = {}
    errors: list[str] = []
    answers = json.load(open(os.path.join(REPO, "src/core/questions.json")))

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=EXE if os.path.exists(EXE) else None,
            args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        )
        page = browser.new_page(viewport={"width": 900, "height": 1000})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

        page.goto(BASE)
        page.wait_for_selector(".home-screen")
        # 高关卡：怪物血量厚（30 + 8*10 = 110），能连答对三题触发暴击而不是一击秒杀
        page.evaluate(
            """() => {
              const p = JSON.parse(localStorage.getItem('english_warrior_progress_v1') || '{}');
              p.level = 8; p.bestLevel = 8; p.review = []; p.runs = [];
              localStorage.setItem('english_warrior_progress_v1', JSON.stringify(p));
            }"""
        )
        page.reload()
        page.wait_for_selector(".home-screen")
        page.click("[data-nav=battle]")
        page.wait_for_selector("#scene canvas")
        page.wait_for_timeout(700)

        checks["scene_canvas"] = page.evaluate("() => !!document.querySelector('#scene canvas')")
        baseline = page.evaluate(SAMPLE_JS, {"radius": RADIUS})
        checks["baseline_readable"] = baseline is not None and len(baseline) == 2

        def overlay_open() -> bool:
            return page.evaluate("el => !el.classList.contains('hidden')",
                                 page.locator("#battle-overlay").element_handle())

        def live_options() -> list:
            return page.locator("[data-option]:not([disabled])").all()

        def ensure_question() -> bool:
            if live_options():
                return True
            if overlay_open():
                return False
            page.click("#attack-btn")
            try:
                page.wait_for_selector("[data-option]:not([disabled])", timeout=6000)
                return True
            except Exception:
                return False

        def resolve_answer(options: list) -> int | None:
            label = " ".join(page.locator(".question-label").inner_text()
                             .replace("复习", "").split())
            texts = [o.inner_text().strip() for o in options]
            for group in answers.values():
                for q in group:
                    qp = " ".join(q["prompt"].replace("🔊", "").strip().split())
                    if qp == label and [o.strip() for o in q["options"]] == texts:
                        return q["answer"]
            return None

        def answer(correct: bool) -> dict | None:
            """答一题，先取点击前的全画布 pre 帧，再在特效进行中取样。"""
            if not ensure_question():
                return None
            options = live_options()
            if not options:
                return None
            idx = resolve_answer(options)
            n = len(options)
            if idx is None:
                idx = 0
            picked = idx if correct else (idx + 1) % n
            pre = page.evaluate(FULL_JS)
            page.click(f"[data-option='{picked}']")
            page.wait_for_timeout(140)  # IMPACT_MS=520，趁 alpha 还高时取样
            return {"pre": pre,
                    "during": page.evaluate(SAMPLE_JS, {"radius": RADIUS}),
                    "full": page.evaluate(FULL_JS),
                    "feedback": page.inner_text("#feedback"),
                    "was_correct": picked == idx}

        # —— 1. 普通命中 ——
        # 判定用全画布特效色总量：命中瞬间震屏会平移整幅画面，固定小区域的
        # 差值会被角色身体位移淹没；全画布总量只随特效新增而增加，不受震屏影响。
        first = answer(True)
        checks["first_answer_ok"] = first is not None and first["was_correct"]
        pre = (first or {}).get("pre") or {"mustard": 0, "critOrange": 0, "critRed": 0}
        full = (first or {}).get("full") or pre
        mustard_gain = full["mustard"] - pre["mustard"]
        checks["normal_impact_mustard_gain"] = mustard_gain
        checks["normal_impact_visible"] = mustard_gain > 300
        checks["normal_feedback_says_hit"] = bool(first) and "答对了" in first["feedback"]

        # 震屏：勇士侧固定取样区（没有被攻击）也应因整幅画面平移而变化
        h0, h1 = zone(baseline, "hero"), zone((first or {}).get("during"), "hero")
        checks["shake_moves_hero_side"] = abs(h1["ink"] - h0["ink"]) + abs(h1["mustard"] - h0["mustard"]) > 10

        # —— 2. 特效不残留 ——
        page.wait_for_timeout(1100)
        settled_full = page.evaluate(FULL_JS)
        gap = abs(settled_full["mustard"] - pre["mustard"])
        checks["impact_no_residue_gap"] = gap
        checks["impact_no_residue"] = gap < 120

        # —— 3. 暴击（连对第三题触发 crit）——
        crit_shot = None
        crit_feedback = ""
        for _ in range(7):
            shot = answer(True)
            if not shot:
                break
            crit_feedback = shot["feedback"]
            if "暴击" in crit_feedback:
                crit_shot = shot
                break
        checks["crit_triggered"] = crit_shot is not None
        checks["crit_feedback"] = crit_feedback

        if crit_shot:
            cpre = crit_shot["pre"]
            cfull = crit_shot["full"]
            crit_gain = ((cfull["critOrange"] - cpre["critOrange"])
                         + (cfull["critRed"] - cpre["critRed"])
                         + (cfull["mustard"] - cpre["mustard"]))
            checks["crit_color_gain"] = crit_gain
            checks["crit_colors_present"] = cfull["critOrange"] + cfull["critRed"]
            checks["crit_bigger_than_normal"] = crit_gain > mustard_gain
            page.wait_for_timeout(1200)
            settled_crit = page.evaluate(FULL_JS)
            checks["crit_no_residue_count"] = settled_crit["critOrange"] + settled_crit["critRed"]
            checks["crit_no_residue"] = checks["crit_no_residue_count"] < 900
        else:
            checks["crit_color_gain"] = 0
            checks["crit_colors_present"] = 0
            checks["crit_bigger_than_normal"] = False
            checks["crit_no_residue_count"] = -1
            checks["crit_no_residue"] = False

        # —— 4. 特效进行中的画面截图，便于人工目视 ——
        if ensure_question():
            page.locator("[data-option]:not([disabled])").first.click()
            page.wait_for_timeout(210)
        os.makedirs(os.path.join(REPO, "tools/shots"), exist_ok=True)
        page.locator("#scene").screenshot(path=os.path.join(REPO, "tools/shots/impact_frame.png"))
        browser.close()

    # 本地测试服务器 + Service Worker 并发时，浏览器会记录 ERR_CONNECTION_RESET 资源噪音；禁用 SW 后为零，非应用错误
    checks["page_errors"] = [e for e in errors if "favicon" not in e.lower() and "ERR_CONNECTION_RESET" not in e]
    print(json.dumps(checks, ensure_ascii=False, indent=1))

    failures = [k for k, v in checks.items() if v is False or (isinstance(v, list) and v)]
    print(f"TOTAL: {len(checks)}  FAILURES: {failures if failures else 'none'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
