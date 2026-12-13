# Decisions after the pre-merge review, 10 Dec 2026

- PR 1 is cut down to milestone 0 only (GPPD plants, clear-sky estimate, globe). Untested adapters move to their milestone branches so every parser lands with real samples: CTUIL, substation matching and readiness to `milestone-1-ctuil`; ECMWF, OSM grid and GEM to `milestone-2-weather`.
- The clear-sky estimate is computed in the browser for the current hour, so the "live" view never freezes between deploys. The Python code in `features/live_output` stays the reference; CI regenerates a fixture from it and the JS test must match within 0.1% of capacity.
- Country outlines are Natural Earth's India point-of-view file, so India's boundary follows the Survey of India line. A test checks Gilgit, Muzaffarabad and Aksai Chin are inside India. Default world outlines are not allowed (CLAUDE.md).
- Russia is hidden from served files because Russia banned publishing power plant and grid locations in December 2026 ([OilPrice, Dec 2026](https://oilprice.com/Latest-Energy-News/World-News/Russia-Bans-Power-Grid-Data-as-Ukrainian-Drones-Close-In.amp.html), cited in `docs/dossier/ideas/renewables-globe/risks.md`). Primary source (the Russian resolution) still to be linked.
- The wrong-data link is an email address set through `VITE_REPORT_EMAIL`, because the repo is private. It is hidden until Vivek chooses an address.
- GPPD is pinned to commit 7a91cfb with a sha256 check, instead of downloading from `master`.
- Left open for Vivek: one database per product or a shared one, and pinning shared code by tag or by commit.
