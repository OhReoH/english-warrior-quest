import { chromium } from 'playwright';

const BASE = 'http://127.0.0.1:4173';
const EXECUTABLE = '/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';

const browser = await chromium.launch({
  executablePath: EXECUTABLE,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });

// 注入一个探针：用同一 Draco 配置加载指定模型并统计几何
await page.goto(BASE, { waitUntil: 'networkidle' });

const report = await page.evaluate(async () => {
  const THREE = await import('/assets/' + performance.getEntriesByType('resource')
    .map((r) => r.name).find((n) => n.includes('three-'))?.split('/').pop());
  return !!THREE;
}).catch(() => false);

// 直接抓渲染场景：从 canvas 像素统计非背景比例
await page.click('[data-nav="battle"]');
await page.waitForTimeout(7000);

async function pixelStats() {
  return page.evaluate(() => new Promise((resolve) => {
    const canvas = document.querySelector('#scene canvas');
    if (!canvas) return resolve({ error: 'no canvas' });
    const w = canvas.width, h = canvas.height;
    const tmp = document.createElement('canvas');
    tmp.width = w; tmp.height = h;
    const ctx = tmp.getContext('2d');
    ctx.drawImage(canvas, 0, 0);
    const data = ctx.getImageData(0, 0, w, h).data;
    // 背景是 0xe9f3ff
    const bg = [233, 243, 255];
    let nonBg = 0, black = 0, total = w * h;
    const hist = new Map();
    for (let i = 0; i < data.length; i += 4) {
      const [r, g, b] = [data[i], data[i + 1], data[i + 2]];
      if (Math.abs(r - bg[0]) < 6 && Math.abs(g - bg[1]) < 6 && Math.abs(b - bg[2]) < 6) continue;
      nonBg++;
      if (r < 12 && g < 12 && b < 12) black++;
      const key = `${Math.round(r / 32) * 32},${Math.round(g / 32) * 32},${Math.round(b / 32) * 32}`;
      hist.set(key, (hist.get(key) ?? 0) + 1);
    }
    const top = [...hist.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
    resolve({ total, nonBg, pctNonBg: +(nonBg / total * 100).toFixed(1), blackPct: +(black / total * 100).toFixed(2), topColors: top });
  }));
}

console.log('BATTLE_PIXELS', JSON.stringify(await pixelStats()));

// 切换到不同角色与怪物，确认多个 Draco 模型都能渲染
async function check(roleNav, level) {
  await page.click('[data-nav="home"]');
  await page.waitForTimeout(400);
}

// 逐模型渲染检查：直接改 localStorage 关卡再进战斗
const levels = [1, 5, 8, 15];
for (const lvl of levels) {
  await page.evaluate((l) => {
    const key = 'english_warrior_progress_v1';
    const p = JSON.parse(localStorage.getItem(key) || '{}');
    p.level = l; p.bestLevel = Math.max(p.bestLevel || 1, l);
    localStorage.setItem(key, JSON.stringify(p));
  }, lvl);
  await page.reload({ waitUntil: 'networkidle' });
  await page.click('[data-nav="battle"]');
  await page.waitForTimeout(6500);
  const stat = await pixelStats();
  const monster = await page.evaluate(() => document.querySelector('.battle-head h1')?.textContent);
  console.log(`LEVEL ${lvl} ${monster}`, JSON.stringify({ pctNonBg: stat.pctNonBg, blackPct: stat.blackPct }));
}

console.log('ERRORS', errors.length, JSON.stringify(errors.slice(0, 6)));
await browser.close();
