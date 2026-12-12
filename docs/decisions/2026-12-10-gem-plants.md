# GEM plants (PR 5)

- Plants source is GEM GIPT September 2026 (CC BY 4.0). TransitionZero-sourced units (TZ ID, CC BY-NC 4.0) are dropped at extract: 18,730 operating units. WRI GPPD stays as fallback (`--plants gppd`).
- One plant per GEM location ID; operating renewable units only; MWp converted to AC at 1.25 and the DC figure kept.
- The XLSX sits behind a form, so it is not fetched by CI. The cleaned extract (1.8 MB gz) is committed with a manifest holding the raw file's sha256.
- 82.8k served plants is under the 100k PMTiles trigger in `docs/scale.md`; load time on the preview decides whether tiles come sooner.
- Plants inside the India point-of-view boundary that the source codes to another country are not served (review of PR 5): 9 in GEM Sept 2026 (6 PAK hydro in PoK incl. Mangla, Neelum-Jhelum, Karot; 1 CHN solar in Aksai Chin; 2 NPL near the border, where the outline is coarse). Hidden, not relabelled India, so the source is not misstated; `meta.hidden_inside_india` gives the count.
- GEM solar units with capacity rating "unknown" (21,830) are taken as AC; this can overstate AC capacity where they are really DC. Shown in the data README.
