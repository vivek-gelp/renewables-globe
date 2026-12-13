// Browser error reports (milestone 6 error tracking). The page sends at most a few short reports per
// visit; the function checks and trims them and writes one log line each, read in Vercel's runtime
// logs. Nothing is stored and no personal data is accepted (no IP, no user agent beyond its family).
export const MAX_REPORT = 2048;
const clip = (v, n) => (typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').slice(0, n) : '');
const int = (v) => (Number.isInteger(v) && v >= 0 && v < 1e7 ? v : null);

/** Parsed JSON body -> a safe log record, or null when it is not a report. */
export function errorRecord(body) {
  if (!body || typeof body !== 'object' || Array.isArray(body)) return null;
  const message = clip(body.message, 300);
  if (!message) return null;
  // keep only the file name of the script, never a full URL with query strings
  const file = clip(body.file, 300).split(/[?#]/)[0].split('/').pop().slice(0, 80);
  const path = clip(body.path, 120).split(/[?#]/)[0];
  const kind = body.kind === 'unhandledrejection' ? 'unhandledrejection' : 'error';
  return { kind, message, file, line: int(body.line), col: int(body.col), path };
}
