import { chromium } from 'playwright';
const EXECUTABLE = '/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
const browser = await chromium.launch({ executablePath: EXECUTABLE });
const page = await browser.newPage();
page.on('response', (r) => { if (r.status() >= 400) console.log('HTTP', r.status(), r.url()); });
page.on('pageerror', (e) => console.log('PAGEERROR', e.message.slice(0, 200)));
await page.goto('http://127.0.0.1:5173/tools/verify.html', { waitUntil: 'networkidle' });
await page.waitForTimeout(10000);
await browser.close();
