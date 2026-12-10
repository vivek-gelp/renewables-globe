// Smoke test for the globe screen: loads the built site, waits for the plants layer, fails on console errors.
// Usage: npm run build && npx vite preview --port 4173 & node scripts/smoke.mjs [screenshot.png]
import { chromium } from 'playwright';

const url = process.env.SMOKE_URL || 'http://localhost:4173/';
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1400, height: 860 } });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
await page.goto(url, { waitUntil: 'load', timeout: 60000 });
await page.waitForFunction(() => /plants shown/.test(document.getElementById('stats')?.textContent || ''), null, { timeout: 60000 });
await page.waitForTimeout(4000);
await page.screenshot({ path: process.argv[2] || 'smoke.png' });
await browser.close();
if (errors.length) { console.error('Console errors:', errors); process.exit(1); }
console.log('smoke ok');
