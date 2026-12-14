import { chromium } from 'playwright';
import fs from 'node:fs';
const EXECUTABLE = '/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const browser = await chromium.launch({ executablePath: EXECUTABLE, args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
const net = [];
page.on('response', (r) => { if (r.url().includes('.glb') || r.url().includes('draco')) net.push(`${r.status()} ${r.url().split('/').slice(-1)[0]} ${r.headers()['content-type']||''}`); });
page.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0,150)));
const levels = [1, 5, 8, 15];
for (const lvl of levels) {
  await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' });
  await page.evaluate((l) => { const k='english_warrior_progress_v1'; const p=JSON.parse(localStorage.getItem(k)||'{}'); p.level=l; p.bestLevel=Math.max(p.bestLevel||1,l); localStorage.setItem(k, JSON.stringify(p)); }, lvl);
  await page.reload({ waitUntil: 'networkidle' });
  await page.click('[data-nav="battle"]');
  await page.waitForTimeout(7000);
  const name = await page.evaluate(() => document.querySelector('.battle-head h1')?.textContent);
  const hintHidden = await page.evaluate(() => document.querySelector('#model-loading')?.classList.contains('hidden'));
  const box = await page.evaluate(() => { const c=document.querySelector('#scene canvas'); if(!c) return null; const r=c.getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; });
  if (box) await page.screenshot({ path: `/tmp/scene_lvl${lvl}.png`, clip: box });
  console.log(`LVL ${lvl} ${name} hintHidden=${hintHidden} canvas=${box?`${box.width}x${box.height}`:'none'}`);
}
console.log('NET', JSON.stringify(net, null, 0));
await browser.close();
