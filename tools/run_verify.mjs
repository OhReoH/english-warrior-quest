import { chromium } from 'playwright';

const BASE = process.env.BASE || 'http://127.0.0.1:5173';
const EXECUTABLE = '/Users/reo.he/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';

const browser = await chromium.launch({
  executablePath: EXECUTABLE,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });

await page.goto(`${BASE}/tools/verify.html`, { waitUntil: 'networkidle' });
await page.waitForFunction(() => window.__VERIFY__ !== undefined, null, { timeout: 120000 });
const result = await page.evaluate(() => window.__VERIFY__);
for (const row of result.rows) {
  console.log(`${row.ok ? 'OK ' : 'BAD'} ${row.name.padEnd(16)} tris ${row.src.tris}->${row.packed.tris} tex ${row.src.textured}->${row.packed.textured} ${row.note}`);
}
console.log(result.pass ? 'DRACO_VERIFY_PASS' : 'DRACO_VERIFY_FAIL');
console.log('PAGE_ERRORS', errors.length, JSON.stringify(errors.slice(0, 5)));
await browser.close();
