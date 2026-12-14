import { chromium } from 'playwright';
const EXECUTABLE = '/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const browser = await chromium.launch({ executablePath: EXECUTABLE, args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
const logs = [];
page.on('console', (m) => logs.push(`[${m.type()}] ${m.text()}`));
page.on('pageerror', (e) => logs.push(`PAGEERROR ${e.message.slice(0,150)}`));

await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' });
await page.click('[data-nav="battle"]');
await page.waitForTimeout(8000);

// 注入探针：检查 mixer 是否存在、动作是否在播放
const state = await page.evaluate(() => {
  const scene = window.__BATTLE_SCENE__ || null;
  if (!scene) return { error: 'no scene ref' };
  // 从 three 场景里找 hero group 的 mixer
  const heroGroup = document.querySelector('#scene')?.querySelector('canvas')?.parentElement?.__three_scene__;
  // 简化：直接打印全局可访问的信息
  return { sceneExists: !!window.__BATTLE_SCENE__ };
});
console.log('STATE', state);

// 触发攻击动画
await page.evaluate(() => {
  if (window.__BATTLE_SCENE__) {
    window.__BATTLE_SCENE__.heroAttack();
  }
});
await page.waitForTimeout(2000);

// 触发受击动画
await page.evaluate(() => {
  if (window.__BATTLE_SCENE__) {
    window.__BATTLE_SCENE__.hit('hero');
  }
});
await page.waitForTimeout(2000);

console.log('LOGS', logs.slice(-10).join('\n'));
await browser.close();
