// Error tracking without a third party: uncaught errors in the page are sent (at most 5 per visit,
// each once) to /api/client-error, which writes them to Vercel's runtime logs. Only the message,
// script file name, line and page path are sent.
const MAX_PER_VISIT = 5;
const sent = new Set();

export function reportFrom(ev, path) {
  if (ev?.type === 'unhandledrejection') {
    const r = ev.reason;
    return { kind: 'unhandledrejection', message: String(r?.message || r || 'rejected promise').slice(0, 300), file: '', line: null, col: null, path };
  }
  return { kind: 'error', message: String(ev?.message || 'error').slice(0, 300), file: String(ev?.filename || '').split(/[?#]/)[0].split('/').pop(), line: ev?.lineno ?? null, col: ev?.colno ?? null, path };
}

export function shouldSend(rep) {
  const key = `${rep.message}|${rep.file}|${rep.line}`;
  if (sent.has(key) || sent.size >= MAX_PER_VISIT) return false;
  sent.add(key);
  return true;
}

export function startErrorTracking(win = window, endpoint = '/api/client-error') {
  const on = (ev) => {
    const rep = reportFrom(ev, win.location.pathname);
    if (!shouldSend(rep)) return;
    const body = JSON.stringify(rep);
    try {
      if (!win.navigator.sendBeacon?.(endpoint, new Blob([body], { type: 'application/json' }))) {
        win.fetch(endpoint, { method: 'POST', body, headers: { 'Content-Type': 'application/json' }, keepalive: true }).catch(() => {});
      }
    } catch { /* never let reporting break the page */ }
  };
  win.addEventListener('error', on);
  win.addEventListener('unhandledrejection', on);
}
