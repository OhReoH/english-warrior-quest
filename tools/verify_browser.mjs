import { chromium } from 'playwright';

const BASE = 'http://127.0.0.1:4173';
// 本机 Playwright 缓存浏览器构建号与 npm 包期望版本可能不一致，显式指定可执行文件。
const EXECUTABLE = '/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';

const browser = await chromium.launch({
  executablePath: EXECUTABLE,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const page = await browser.newPage();

const errors = [];
const glb = [];
page.on('console', (msg) => {
  if (msg.type() === 'error') errors.push(msg.text());
});
page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));
page.on('response', (res) => {
  if (res.url().includes('/models/')) glb.push(`${res.status()} ${res.url().split('/').pop()}`);
});
page.on('requestfailed', (req) => {
  if (req.url().includes('/models/') || req.url().includes('draco')) {
    errors.push(`requestfailed: ${req.url()} ${req.failure()?.errorText}`);
  }
});

await page.goto(BASE, { waitUntil: 'networkidle' });
console.log('HOME_OK');

// 进入战斗
await page.click('[data-nav="battle"]');
await page.waitForTimeout(6000);

const state = await page.evaluate(() => {
  const canvas = document.querySelector('#scene canvas');
  const hint = document.querySelector('#model-loading');
  return {
    hasCanvas: !!canvas,
    canvasSize: canvas ? `${canvas.width}x${canvas.height}` : null,
    loadingHidden: hint ? hint.classList.contains('hidden') : null,
  };
});
console.log('BATTLE_STATE', JSON.stringify(state));

await page.screenshot({ path: '/tmp/draco_battle.png' });

// 出题答题走一轮
await page.click('#attack-btn');
await page.waitForTimeout(1200);
const questionShown = await page.evaluate(() => !!document.querySelector('.option'));
console.log('QUESTION_SHOWN', questionShown);
if (questionShown) {
  await page.click('.option');
  await page.waitForTimeout(1600);
}

// 商店页与成绩页
await page.click('[data-nav="home"]');
await page.waitForTimeout(500);
await page.click('[data-nav="shop"]');
await page.waitForTimeout(600);
const shopCards = await page.evaluate(() => document.querySelectorAll('.item-card').length);
console.log('SHOP_CARDS', shopCards);
await page.screenshot({ path: '/tmp/shop.png' });

await page.click('[data-nav="home"]');
await page.waitForTimeout(500);
await page.click('[data-nav="scores"]');
await page.waitForTimeout(600);
const scores = await page.evaluate(() => ({
  tiles: document.querySelectorAll('.score-tile').length,
  tableRows: document.querySelectorAll('.run-table tbody tr').length,
}));
console.log('SCORES', JSON.stringify(scores));
await page.screenshot({ path: '/tmp/scores.png' });

console.log('GLB_RESPONSES', JSON.stringify(glb));
console.log('ERRORS', errors.length, JSON.stringify(errors.slice(0, 8)));
await browser.close();
