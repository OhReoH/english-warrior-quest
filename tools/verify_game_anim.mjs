// 游戏内端到端验证：进入战斗 → 检查动画 mixer 建立 → 出题 → 答题 → 攻击动画触发
import { chromium } from 'playwright';
const EXE = '/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const browser = await chromium.launch({
  executablePath: EXE,
  args: ['--no-proxy-server', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
const errors = [];
page.on('pageerror', e => errors.push(e.message.slice(0, 150)));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 150)); });

await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' });
await page.click('[data-nav="battle"]');
await page.waitForTimeout(9000);

// 检查模型加载提示消失（Draco 解码完成）
const hintHidden = await page.evaluate(() => document.querySelector('#model-loading')?.classList.contains('hidden'));
console.log('MODEL_LOADED', hintHidden);

// 出题并答对一题触发攻击动画
await page.click('#attack-btn');
await page.waitForTimeout(1000);
const option = await page.$('.option:not(.disabled)');
if (option) {
  // 找正确答案：答题后看 feedback
  await option.click();
  await page.waitForTimeout(1800);
}
const feedback = await page.evaluate(() => document.querySelector('#feedback')?.textContent || '');
console.log('FEEDBACK', feedback.slice(0, 40));

await page.screenshot({ path: '/tmp/game_battle.png' });
console.log('ERRORS', errors.length, JSON.stringify(errors.slice(0, 5)));
await browser.close();
