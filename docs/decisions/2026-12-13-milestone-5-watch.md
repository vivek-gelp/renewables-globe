# Milestone 5: watch without an account first (13 Dec 2026)

- The spec's milestone 5 is "sign-in, watch, email on change". Sign-in needs a database (Supabase: both free projects are in use; Vivek's plan choice is open) and email needs a sender (provider and from-address; Vivek's choice, may cost money). Neither is chosen, and Vivek asked for the remaining versions to be built overnight without him, so this milestone builds everything that needs neither:
  - a watch list kept in the browser (localStorage, key `globe.watched.v1`); watched cards are listed first;
  - "what changed" between the two latest declarations, with before/after MW and the PDF page (`features/watch`, served as `/data/changes.json`);
  - an Atom feed of those changes (`/data/feed.xml`), so anyone can get alerts in a feed reader or a feed-to-email service today;
  - the alert email, rendered from the same events as a test `.eml` (`services/jobs/watch_changes --test-alerts`), with a `.invalid` sender so it can never be mailed by mistake;
  - a daily CTUIL check in GitHub Actions (`services/jobs/check_ctuil`, `.github/workflows/ctuil-watch.yml`).
- A new declaration never goes live on its own. The daily check commits a file that passes its own totals check to a `ctuil-watch/<date>` branch and opens an issue listing the changes (GitHub emails the repo's watchers, so Vivek hears about it now). Publishing is a normal PR from that branch, reviewed like any other. Reason: every number on a card must match the PDF; a bad parse should not reach users unreviewed.
- Change threshold: 1 MW (smaller moves are rounding). A station that skipped the previous declaration but was listed earlier is not "new" and gets no delta.
- When Vivek picks the database and sender: sign-in (Supabase Auth, magic link), a `watches` table (user id, CTUIL name, created), and a send step after `check_ctuil` that uses `render_alert`. The browser watch list can then be offered for import after sign-in.
