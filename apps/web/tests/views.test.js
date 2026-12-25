import { test } from 'node:test';
import assert from 'node:assert/strict';
import { VIEWS, nextSheet, setupViews, viewFromUrl } from '../src/views.js';

test('viewFromUrl reads the hash, and ?ss= opens India', () => {
  assert.equal(viewFromUrl('#india', ''), 'india');
  assert.equal(viewFromUrl('#site', '?ss=Bhadla'), 'site');
  assert.equal(viewFromUrl('', '?ss=Bhadla-II'), 'india');
  assert.equal(viewFromUrl('#nonsense', ''), 'globe');
  assert.equal(viewFromUrl('', ''), 'globe');
});

test('nextSheet cycles peek, half, full', () => {
  assert.equal(nextSheet('peek'), 'half');
  assert.equal(nextSheet('half'), 'full');
  assert.equal(nextSheet('full'), 'peek');
  assert.equal(nextSheet(undefined), 'peek');
});

// A small stand-in for the page: three tabs, their panels, the sheet and the skip link
function page(hash = '', search = '') {
  const el = (id, extra = {}) => ({ id, hidden: false, dataset: {}, attrs: {}, on: {}, focused: 0,
    setAttribute(k, v) { this.attrs[k] = v; }, focus() { this.focused += 1; },
    addEventListener(k, f) { this.on[k] = f; }, ...extra });
  const els = Object.fromEntries(['panel', 'sheet-handle', 'skip', 'views', ...VIEWS.map((v) => `view-${v}`)].map((id) => [id, el(id)]));
  for (const v of VIEWS) els[`tab-${v}`] = el(`tab-${v}`, { hidden: v !== 'globe', dataset: { view: v } });
  els.panel.dataset.sheet = 'peek';
  const win = { location: { hash, search, get href() { return `https://x.test/${this.search}${this.hash}`; } }, on: {},
    addEventListener(k, f) { this.on[k] = f; },
    history: { replaceState: (_, __, url) => { win.location.hash = url.hash; } } };
  const doc = { getElementById: (id) => els[id], querySelectorAll: () => VIEWS.map((v) => els[`tab-${v}`]) };
  return { els, win, views: setupViews(doc, win) };
}

test('a link opens its tab once the data is in, unless the user picked another tab first', () => {
  const a = page('#site');
  a.views.enable('site');
  assert.equal(a.win.__view, 'site');
  assert.equal(a.els.panel.dataset.sheet, 'half');
  const b = page('#site');
  b.views.enable('india');
  b.els['tab-india'].on.click();
  b.views.enable('site');
  assert.equal(b.win.__view, 'india');
});

test('a hash change to a tab that is still loading is remembered', () => {
  const { win, views } = page();
  win.location.hash = '#india';
  win.on.hashchange();
  assert.notEqual(win.__view, 'india');
  views.enable('india');
  assert.equal(win.__view, 'india');
});

test('Globe stays Globe on reload when the link carries ?ss=', () => {
  const { els, win } = page('', '?ss=Bhadla-II');
  els['tab-globe'].on.click();
  assert.equal(viewFromUrl(win.location.hash, win.location.search), 'globe');
});

test('the skip link opens the phone sheet and keeps the tab', () => {
  const { els, win, views } = page('#india');
  views.enable('india');
  els.panel.dataset.sheet = 'peek';
  els.skip.on.click({ preventDefault() {} });
  assert.equal(els.panel.dataset.sheet, 'half');
  assert.equal(els.views.focused, 1);
  assert.equal(win.__view, 'india');
});
