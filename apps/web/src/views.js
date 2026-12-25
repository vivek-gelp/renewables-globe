// Panel views (Globe / India grid / Site screening) as ARIA tabs with #globe, #india, #site deep links,
// and the phone bottom sheet (peek, half, full). A view's tab shows once its data has loaded.
export const VIEWS = ['globe', 'india', 'site'];
const SHEET = ['peek', 'half', 'full'];

/** The view a URL asks for: #india / #site, or ?ss= (a substation link) which opens India. */
export function viewFromUrl(hash, search) {
  const h = String(hash || '').replace('#', '');
  if (VIEWS.includes(h)) return h;
  if (new URLSearchParams(search || '').get('ss')) return 'india';
  return 'globe';
}

/** Next sheet height when the handle is pressed: peek -> half -> full -> peek. */
export function nextSheet(current) {
  return SHEET[(SHEET.indexOf(current) + 1) % SHEET.length];
}

export function setupViews(doc = document, win = window) {
  const panel = doc.getElementById('panel');
  const tabs = () => [...doc.querySelectorAll('[role="tab"]')].filter((t) => !t.hidden);
  let wanted = viewFromUrl(win.location.hash, win.location.search);

  function setSheet(state) {
    panel.dataset.sheet = state;
    const handle = doc.getElementById('sheet-handle');
    handle.setAttribute('aria-expanded', String(state !== 'peek'));
    handle.setAttribute('aria-label', state === 'full' ? 'Show less of the panel' : 'Show more of the panel');
  }

  function show(view, { focus = false, push = true } = {}) {
    const tab = doc.getElementById(`tab-${view}`);
    if (!tab || tab.hidden) return false;
    for (const v of VIEWS) {
      const t = doc.getElementById(`tab-${v}`);
      const on = v === view;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      doc.getElementById(`view-${v}`).hidden = !on;
    }
    if (focus) tab.focus();
    if (push && win.history?.replaceState) {
      const url = new URL(win.location.href);
      // ?ss= alone opens India, so Globe has to be named while it is there
      url.hash = view === 'globe' && !url.searchParams.get('ss') ? '' : view;
      win.history.replaceState(null, '', url);
    }
    if (panel.dataset.sheet === 'peek') setSheet('half');
    doc.getElementById('views').scrollTop = 0;
    win.__view = view;
    return true;
  }

  // A tab the user picks wins over a link's tab that is still waiting for its data
  function pick(view, opts) {
    wanted = null;
    show(view, opts);
  }

  doc.querySelectorAll('[role="tab"]').forEach((t) => {
    t.addEventListener('click', () => pick(t.dataset.view));
    t.addEventListener('keydown', (e) => {
      const list = tabs();
      const i = list.indexOf(t);
      let j = null;
      if (e.key === 'ArrowRight') j = (i + 1) % list.length;
      if (e.key === 'ArrowLeft') j = (i - 1 + list.length) % list.length;
      if (e.key === 'Home') j = 0;
      if (e.key === 'End') j = list.length - 1;
      if (j == null) return;
      e.preventDefault();
      pick(list[j].dataset.view, { focus: true });
    });
  });
  doc.getElementById('sheet-handle').addEventListener('click', () => setSheet(nextSheet(panel.dataset.sheet)));
  // On a phone the panel's content is hidden while the sheet peeks, so the skip link opens it first
  doc.getElementById('skip').addEventListener('click', (e) => {
    e.preventDefault();
    if (panel.dataset.sheet === 'peek') setSheet('half');
    doc.getElementById('views').focus();
  });
  win.addEventListener('hashchange', () => {
    const view = viewFromUrl(win.location.hash, win.location.search);
    wanted = show(view, { push: false }) ? null : view;
  });

  return {
    show,
    /** Reveal a view's tab once its data is in; open it if the URL asked for it. */
    enable(view) {
      doc.getElementById(`tab-${view}`).hidden = false;
      if (wanted === view) { wanted = null; show(view, { push: false }); }
    },
  };
}
