// Watch a substation without an account: the list lives in this browser (localStorage), and the
// latest declaration's changes come from /data/changes.json (services/jobs/watch_changes).
// Email alerts need sign-in and a sender; until then the Atom feed (/data/feed.xml) is the alert.
import { escapeHtml, mw } from './format.js';

const KEY = 'globe.watched.v1';
const HOUR = { solar: 'solar hours', nonsolar: 'non-solar hours' };

function store() {
  try { return globalThis.localStorage || null; } catch { return null; }
}

export function loadWatched(s = store()) {
  try {
    const v = JSON.parse(s?.getItem(KEY) || '[]');
    return Array.isArray(v) ? v.filter((x) => typeof x === 'string').slice(0, 200) : [];
  } catch { return []; }
}

export function toggleWatched(name, s = store()) {
  const list = loadWatched(s);
  const next = list.includes(name) ? list.filter((n) => n !== name) : [...list, name];
  try { s?.setItem(KEY, JSON.stringify(next)); } catch { /* private mode: watch for this visit only */ }
  return next;
}

export function describe(e) {
  const h = HOUR[e.hour];
  if (e.kind === 'new') return `new: ${mw(e.after_mw)} in ${h}`;
  if (e.kind === 'not_in_latest') return `not listed (was ${mw(e.before_mw)} in ${h})`;
  if (e.delta_mw == null) return `${h}: ${e.before_mw == null ? 'not stated' : mw(e.before_mw)} to ${e.after_mw == null ? 'not stated' : mw(e.after_mw)}`;
  return `${h}: ${mw(e.before_mw)} to ${mw(e.after_mw)} (${e.delta_mw > 0 ? '+' : '−'}${mw(Math.abs(e.delta_mw))})`;
}

/** Events grouped by substation, watched ones first; others capped at `others`. */
export function groupChanges(changes, watched = [], others = 6) {
  const by = new Map();
  for (const e of changes?.events || []) {
    if (!by.has(e.name)) by.set(e.name, { name: e.name, display_name: e.display_name, events: [] });
    by.get(e.name).events.push(e);
  }
  const all = [...by.values()];
  const mine = all.filter((g) => watched.includes(g.name));
  const rest = all.filter((g) => !watched.includes(g.name));
  return { mine, rest: rest.slice(0, others), restCount: rest.length };
}

export function renderChanges(changes, watched = []) {
  if (!changes?.latest || !changes.previous) return '';
  const { mine, rest, restCount } = groupChanges(changes, watched);
  const li = (g, star) => `<li>${star ? '★ ' : ''}<b>${escapeHtml(g.display_name)}</b>: ${g.events.map((e) => escapeHtml(describe(e))).join('; ')}`
    + ` <a href="${escapeHtml(g.events[0].url || '#')}" target="_blank" rel="noopener">PDF${g.events[0].page ? ` p.${escapeHtml(g.events[0].page)}` : ''}</a></li>`;
  const watchedNone = watched.length && !mine.length ? '<li>None of the substations you watch changed.</li>' : '';
  return `<div class="changes"><p class="note"><b>What changed</b> in CTUIL's declaration of ${escapeHtml(changes.latest)} (vs ${escapeHtml(changes.previous)}): ${(changes.events || []).length} changes at ${restCount + mine.length} substations.</p>
    <ul>${mine.map((g) => li(g, true)).join('')}${watchedNone}${rest.map((g) => li(g, false)).join('')}</ul>
    <p class="note">Watch a substation with ☆ on its card (kept in this browser). Get alerts in any feed reader: <a href="/data/feed.xml">changes feed</a>. Email alerts come with sign-in.</p></div>`;
}

export function watchButton(name, watched) {
  const on = watched.includes(name);
  return `<button class="watch${on ? ' on' : ''}" data-watch="${escapeHtml(name)}" aria-pressed="${on}" title="${on ? 'Stop watching' : 'Watch this substation'}">${on ? '★ Watching' : '☆ Watch'}</button>`;
}

/** ?ss=NAME deep link (from the feed or an alert) -> the search text that shows that card. */
export function deepLinkQuery(search, doc) {
  const name = new URLSearchParams(search || '').get('ss');
  if (!name) return '';
  const s = (doc?.substations || []).find((x) => x.name === name);
  return s ? s.display_name : '';
}
