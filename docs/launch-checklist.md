# Launch checklist (milestone 6)

From the build framework's release list and `docs/spec.md`. Ticked items were checked on the deployed site.

| Item | Status | Where |
|---|---|---|
| Licences and attributions shown | Done | Map footer (Natural Earth, Survey of India boundary, GEM CC BY 4.0, ECMWF CC BY 4.0); "Sources and licences" list in the panel, one line per source including OSM (ODbL, grid layer) and CTUIL (terms not stated, India readiness) |
| Data dates shown | Done | Every plant popup (record date), grid popups (OSM as-of and age), readiness cards (declaration date and PDF page), "what changed" list (declaration dates); cards over 180 days old turn grey |
| Stale data looks stale | Done | Readiness grey after 180 days; weather falls back to clear-sky and says so |
| Error tracking on | Done (basic) | Uncaught browser errors go to `/api/client-error` and Vercel's runtime logs (`apps/web/src/errors.js`). Upgrade path: a hosted tracker (Sentry free tier) needs an account Vivek creates |
| Usage analytics on | Done (enabled in the Vercel project, Hobby, 13 Dec) | Vercel Web Analytics (cookieless, free 50,000 events a month). Page views of `/` count globe visits; the first India interaction of a visit counts as `/india` (spec: 20+ clicks into readiness cards). Must be switched on in the Vercel project (Analytics tab) |
| Way to report wrong data | Waiting on Vivek | The "Report it" link appears when `VITE_REPORT_EMAIL` is set in Vercel. Vivek said "none for now" (10 Dec); options: an address, or a GitHub token so reports open issues |
| Live estimate checked | Running | Daily accuracy job vs Energy-Charts (Germany); India waits on a reachable source |
| CTUIL terms of use | Waiting on Vivek | Gate 4: figures shown with links to the PDFs, PDFs not resold |
| Five named users | Waiting on Vivek | Gate 2 and the success measure |
| Paid plan for commercial use | Waiting on Vivek | Vercel Hobby is non-commercial; needed before charging |
