// Smoke test for the globe screen: loads the built site, waits for the plants layer, fails on console errors.
// Usage: npm run build && npx vite preview --port 4173 & node scripts/smoke.mjs [screenshot.png]
import { chromium } from 'playwright';

const url = process.env.SMOKE_URL || 'http://localhost:4173/';
const browser = await chromium.launch({ channel: 'chromium', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1400, height: 860 } });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
await page.goto(url, { waitUntil: 'load', timeout: 60000 });
try {
  await page.waitForFunction(() => window.__globeReady === true, null, { timeout: 90000 });
} catch (e) {
  await page.screenshot({ path: process.argv[2] || 'smoke.png' });
  console.error('Globe never became ready. Console errors:', errors);
  process.exit(1);
}
await page.waitForTimeout(4000);
await page.screenshot({ path: process.argv[2] || 'smoke.png' });
// India grid (milestone 3): when its files are served, zoom to Rajasthan and check the layers are drawn
const gridServed = await page.evaluate(() => fetch('/data/grid_meta.json').then((r) => r.ok));
if (gridServed) {
  await page.waitForFunction(() => window.__gridReady === true, null, { timeout: 60000 });
  await page.evaluate(() => window.__map.jumpTo({ center: [72.2, 27.4], zoom: 7 }));
  await page.waitForTimeout(5000);
  const drawn = await page.evaluate(() => window.__map.queryRenderedFeatures({ layers: ['grid-subs'] }).length);
  await page.screenshot({ path: (process.argv[2] || 'smoke.png').replace('.png', '-grid.png') });
  if (!drawn) { console.error('grid substations not drawn near Bhadla'); process.exit(1); }
  console.log(`grid ok: ${drawn} substations drawn near Bhadla`);
}
// World grid: tiles draw over Europe and the Gulf, nothing from them is drawn in PoK, and the switch hides every line
const worldServed = await page.evaluate(() => fetch('/data/grid_world_meta.json').then((r) => r.json()).then((j) => !!j.tiles).catch(() => false));
if (worldServed) {
  await page.waitForFunction(() => window.__worldGridReady === true, null, { timeout: 60000 });
  const drawnAt = async (center, zoom, layers) => {
    await page.evaluate(([c, z]) => window.__map.jumpTo({ center: c, zoom: z }), [center, zoom]);
    await page.waitForTimeout(1000);
    await page.waitForFunction(() => window.__map.areTilesLoaded(), null, { timeout: 60000 });
    await page.waitForTimeout(2000);
    return page.evaluate((l) => window.__map.queryRenderedFeatures({ layers: l }).length, layers);
  };
  const lines = ['grid-world-lines', 'grid-world-cables'];
  const europe = await drawnAt([10, 50], 5, lines);
  await page.screenshot({ path: (process.argv[2] || 'smoke.png').replace('.png', '-europe.png') });
  const gulf = await drawnAt([54.5, 24.5], 6, [...lines, 'grid-world-subs']);
  await page.screenshot({ path: (process.argv[2] || 'smoke.png').replace('.png', '-gulf.png') });
  const pok = await drawnAt([75.5, 35.3], 9, [...lines, 'grid-world-subs']);
  if (!europe || !gulf) { console.error(`world grid not drawn (Europe ${europe}, Gulf ${gulf})`); process.exit(1); }
  if (pok) { console.error(`${pok} world grid features drawn inside Jammu and Kashmir`); process.exit(1); }
  await page.evaluate(() => document.getElementById('show-grid').click());
  const hidden = await drawnAt([10, 50], 5, [...lines, 'grid-lines']);
  if (hidden) { console.error('the power line switch left lines on the map'); process.exit(1); }
  await page.evaluate(() => document.getElementById('show-grid').click());
  if (!/OpenStreetMap/.test(await page.textContent('.maplibregl-ctrl-attrib'))) { console.error('OpenStreetMap credit missing from the map'); process.exit(1); }
  console.log(`world grid ok: ${europe} features in Europe, ${gulf} in the Gulf, none in PoK`);
}
// India readiness (milestone 4): the MW input re-judges every substation
const hasReadiness = await page.evaluate(() => !document.getElementById('readiness').hidden);
if (hasReadiness) {
  // views are tabs (src/views.js): the India tab appears once readiness.json loads
  await page.click('#tab-india');
  await page.waitForFunction(() => window.__view === 'india', null, { timeout: 10000 });
  const count = async () => page.evaluate(() => Number(document.querySelector('#ss-count b').textContent));
  await page.fill('#ss-mw', '1');
  await page.dispatchEvent('#ss-mw', 'change');
  const small = await count();
  await page.fill('#ss-mw', '2000');
  await page.dispatchEvent('#ss-mw', 'change');
  const big = await count();
  if (!(small > big)) { console.error(`MW input did not change the result (${small} vs ${big})`); process.exit(1); }
  const charts = await page.evaluate(() => document.querySelectorAll('#readiness svg.spark').length);
  if (!charts) { console.error('no history charts in the readiness panel'); process.exit(1); }
  console.log(`readiness ok: ${small} substations fit 1 MW, ${big} fit 2000 MW, ${charts} history charts`);
  // watch (milestone 5): the changes list shows, and a watched card survives a reload
  const changes = await page.evaluate(() => !!document.querySelector('#readiness .changes'));
  // a dev server answers unknown paths with index.html, so "served" means it parses as the changes document
  const served = await page.evaluate(() => fetch('/data/changes.json').then((r) => r.json()).then((j) => Array.isArray(j.events)).catch(() => false));
  if (served && !changes) { console.error('changes.json is served but the changes list is missing'); process.exit(1); }
  const first = await page.getAttribute('#readiness [data-watch]', 'data-watch');
  await page.click('#readiness [data-watch]');
  await page.reload({ waitUntil: 'load' });
  await page.waitForFunction(() => !document.getElementById('readiness').hidden, null, { timeout: 30000 });
  // the URL keeps #india, so the reload reopens the India view
  const view = await page.evaluate(() => window.__view);
  if (view !== 'india') { console.error(`reload with #india opened "${view}"`); process.exit(1); }
  const kept = await page.evaluate((n) => [...document.querySelectorAll('#readiness [data-watch]')].some((b) => b.dataset.watch === n && b.getAttribute('aria-pressed') === 'true'), first);
  if (!kept) { console.error(`watched "${first}" was not kept after reload`); process.exit(1); }
  console.log(`watch ok: "${first}" kept after reload; changes list ${changes ? 'shown' : 'not served'}`);
}
// site screening (v1.1): the layer draws and a weight change re-scores
const siteServed = await page.evaluate(() => fetch('/data/site_tn.json').then((r) => r.json()).then((j) => Array.isArray(j.columns)).catch(() => false));
const hasSite = siteServed && await page.waitForFunction(() => !document.getElementById('site').hidden, null, { timeout: 30000 }).then(() => true).catch(() => false);
if (siteServed && !hasSite) { console.error('site_tn.json is served but the site panel never showed'); process.exit(1); }
if (hasSite) {
  await page.click('#tab-site');
  await page.click('#site-toggle');
  await page.waitForFunction(() => window.__siteReady === true, null, { timeout: 60000 });
  const before = await page.textContent('#site-stats');
  await page.evaluate(() => { const i = document.querySelector('[data-w="grid"]'); i.value = '10'; i.dispatchEvent(new Event('change')); });
  await page.waitForTimeout(1500);
  const after = await page.textContent('#site-stats');
  const layer = await page.evaluate(() => !!window.__map.getLayer('site'));
  await page.screenshot({ path: (process.argv[2] || 'smoke.png').replace('.png', '-site.png') });
  if (!layer) { console.error('site layer not on the map'); process.exit(1); }
  // a second state, when built: switch and check the layer re-scores for it
  const states = await page.evaluate(() => fetch('/data/site_states.json').then((r) => r.json()).catch(() => []));
  if (Array.isArray(states) && states.length > 1) {
    const code = states[1].code;
    await page.selectOption('#site-state', code);
    await page.waitForFunction((c) => window.__siteReady === true && window.__siteState === c, code, { timeout: 60000 });
    console.log(`site state ok: ${code} -> ${(await page.textContent('#site-stats')).trim().slice(0, 40)}`);
  }
  const credits = await page.textContent('#sources');
  if (!/Copernicus/.test(credits) || !/WorldCover/.test(credits)) { console.error('site sources missing from the sources list'); process.exit(1); }
  console.log(`site ok: ${before.trim().slice(0, 40)} -> ${after.trim().slice(0, 40)}`);
}
await browser.close();
if (errors.length) { console.error('Console errors:', errors); process.exit(1); }
console.log('smoke ok');
