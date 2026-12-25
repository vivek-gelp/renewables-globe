// Opens the live globe in a real browser and looks at it over Europe, the Gulf and India, desktop and phone width.
import { chromium } from 'playwright';
import fs from 'fs';
const URL = 'https://renewables-globe.vercel.app/';
const b = await chromium.launch({ channel: 'chromium', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const out = [];
for (const [dev, w, h, z] of [['desktop', 1400, 860, 0], ['phone', 390, 844, -0.9]]) {
  const p = await b.newPage({ viewport: { width: w, height: h } });
  const errs = []; let kb = 0, tileReqs = 0; const codes = {};
  p.on('console', (m) => m.type() === 'error' && errs.push(m.text().slice(0, 300))); p.on('pageerror', (e) => errs.push(String(e).slice(0, 300)));
  p.on('response', (r) => { if (r.url().includes('.pmtiles')) { tileReqs++; codes[r.status()] = (codes[r.status()] || 0) + 1; kb += (+r.headers()['content-length'] || 0) / 1024; } });
  const t0 = Date.now(); await p.goto(URL); 
  const ok = await p.waitForFunction(() => window.__globeReady && window.__worldGridReady && window.__gridReady, null, { timeout: 90000 }).then(() => true).catch(() => false);
  const ready = Date.now() - t0; await p.waitForTimeout(2500);
  out.push({ dev, ok, ready_ms: ready, opening_kb: Math.round(kb), when: await p.textContent('#when'), note: await p.textContent('#grid-note'), gridError: await p.evaluate(() => document.getElementById('grid-error')?.hidden) });
  await p.screenshot({ path: `shots/${dev}-open.png` });
  for (const [name, lon, lat, zoom] of [['europe', 10, 50, 4.8], ['gulf', 52, 25, 5.8], ['india', 79, 22, 4.6], ['pok', 75.5, 35.3, 8]]) {
    await p.evaluate(([c, zz]) => window.__map.jumpTo({ center: c, zoom: zz }), [[lon, lat], zoom + z]);
    await p.waitForTimeout(800); await p.waitForFunction(() => window.__map.areTilesLoaded(), null, { timeout: 60000 }).catch(() => {}); await p.waitForTimeout(2500);
    const n = await p.evaluate(() => { const q = (l) => window.__map.queryRenderedFeatures({ layers: l }).length; return { world: q(['grid-world-lines', 'grid-world-cables']), worldSubs: q(['grid-world-subs']), india: q(['grid-lines']) }; });
    out.push({ dev, name, ...n }); await p.screenshot({ path: `shots/${dev}-${name}.png` });
  }
  await p.click('#tab-india'); await p.waitForTimeout(800); await p.screenshot({ path: `shots/${dev}-india-tab.png` });
  out.push({ dev, tab: await p.evaluate(() => [window.__view, document.querySelectorAll('#readiness .card').length, document.getElementById('panel').dataset.sheet]) });
  await p.click('#tab-site').catch((e) => errs.push('site tab ' + String(e).slice(0, 80))); await p.waitForTimeout(800); await p.screenshot({ path: `shots/${dev}-site-tab.png` });
  out.push({ dev, tileReqs, codes, total_kb: Math.round(kb), errs }); await p.close();
}
await b.close(); fs.writeFileSync('shots/result.json', JSON.stringify(out, null, 1)); console.log(JSON.stringify(out, null, 1));
