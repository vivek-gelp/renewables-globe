# Shared source register

Per-country websites (where each country publishes grid and plant data) are in `data/registry/` (sources/v1). This file keeps the detailed licence findings.

One line per source checked by any idea thread. Licence column says what was actually read.

| Source | Used by | Licence finding | Checked |
|---|---|---|---|
| Copernicus DEM GLO-30 | site-selection-map | Licence PDF read: free, worldwide, commercial OK, attribution + no-liability notice | 10 Dec 2026 |
| WDPA protected areas | site-selection-map | Terms page failed to load; commercial use believed to need IBAT licence | 10 Dec 2026, to confirm |
| NRSC Bhuvan flood hazard atlas | site-selection-map | Commercial redistribution terms unclear | 10 Dec 2026, to confirm |
| JRC Global Surface Water | site-selection-map | EC reuse notice page did not load | 10 Dec 2026, to confirm |
| CTUIL margin PDFs | site-selection-map, grid-availability-map | Reuse terms not stated | 10 Dec 2026, to confirm |
| Copernicus CAMS (PM2.5, PM10) and ERA5 rain | cleaning-optimizer | Copernicus licence read: any lawful purpose incl. redistribution; credit Copernicus + no-liability notice | 10 Dec 2026 |
| RdTools (NREL) | cleaning-optimizer | MIT, repo licence shown on GitHub | 10 Dec 2026 |
| Open-Meteo forecast API | cleaning-optimizer | Code AGPL; commercial API paid; terms not read | 10 Dec 2026, to confirm |
| RPC weekly DSM accounts and monthly REAs (e.g. erpc.gov.in) | revenue-leak-finder | Reuse terms not stated; listing opened, files not sampled | 10 Dec 2026, to confirm |
| IEX market prices | revenue-leak-finder | Terms not read; redistribution likely restricted | 10 Dec 2026, to confirm |
| Grid-India frequency data | revenue-leak-finder | Not yet located or read | 10 Dec 2026, to do |
| Inverter/SCB data (Huawei SmartPVMS, Sungrow iSolarCloud APIs) | plant-twin, thermal-inspection | Customer contract, read-only | 10 Dec 2026, not sampled |
| Raptor Maps InfraredSolarModules (20k IR crops) | thermal-inspection | README states no licence; zip licence not read | 10 Dec 2026, to confirm |
| PV-Hawk (drone IR video to modules) | thermal-inspection | MIT per repo page; licence file not opened | 10 Dec 2026, to confirm |
| Grid-India daily PSP reports | forecasting-vs-demand | No open licence stated (per RE-FUSED authors); publish derived numbers only | 10 Dec 2026, to confirm |
| RE-FUSED state-day panel (Zenodo) | forecasting-vs-demand | CC BY 4.0 data, MIT code, per preprint page | 10 Dec 2026 |
| Open-Meteo forecast API | forecasting-vs-demand | Pricing page read: data CC BY 4.0, free tier non-commercial, paid plans include commercial use; satellite radiation needs Professional | 10 Dec 2026 |
| Global Energy Monitor GIPT | forecasting-vs-demand, globe | Download page states no licence | 10 Dec 2026, to confirm |
| CEA API | forecasting-vs-demand | API list page states no terms | 10 Dec 2026, to confirm |
| GEM tracker data (download wording) | renewables-globe | CC BY 4.0 unless noted, per third-party quote; commercial exemption form exists; GEM page itself not yet read | 10 Dec 2026, to confirm |
| Global Renewables Watch | renewables-globe | MIT per GEE community catalog; data to Q2 2024 | 10 Dec 2026 |
| TransitionZero TZ-SAM | renewables-globe | CC BY-NC 4.0, terms page read; commercial needs licence | 10 Dec 2026 |
| OpenStreetMap power (Open Infrastructure Map) | renewables-globe, grid-availability-map | ODbL data, CC BY 4.0 design, copyright page read | 10 Dec 2026 |
| ECMWF real-time open data | renewables-globe, forecasting-vs-demand | CC BY 4.0 from 1 Oct 2025, ECMWF news page read | 10 Dec 2026 |
| God's Eye View code | renewables-globe | MIT, LICENSE file read; trademark not licensed; Cesium ion free tier non-commercial | 10 Dec 2026 |
| World Monitor code | renewables-globe | AGPL-3.0-only, LICENSE file read; commercial licence offered | 10 Dec 2026 |
| NIWE wind masts and SRRA solar stations | forecasting-vs-demand | Access terms not published; request research access | 10 Dec 2026, to do |
