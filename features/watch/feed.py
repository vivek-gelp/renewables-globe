"""Atom feed of the latest declaration's changes, so anyone can follow a substation in a feed reader
(or an email-from-feed service) without an account. One entry per substation, both hour types in it."""
from __future__ import annotations

import urllib.parse
from xml.sax.saxutils import escape

HOUR_LABEL = {"solar": "solar hours", "nonsolar": "non-solar hours"}


def _mw(v) -> str:
    return "not stated" if v is None else f"{v:,.0f} MW"


def describe(e: dict) -> str:
    h = HOUR_LABEL[e["hour"]]
    if e["kind"] == "new":
        return f"New in this declaration: {_mw(e['after_mw'])} margin in {h}."
    if e["kind"] == "not_in_latest":
        return f"Not listed in this declaration (was {_mw(e['before_mw'])} in {h})."
    if e["delta_mw"] is None:
        return f"Margin in {h} changed from {_mw(e['before_mw'])} to {_mw(e['after_mw'])}."
    verb = "rose" if e["delta_mw"] > 0 else "fell"
    return f"Margin in {h} {verb} from {_mw(e['before_mw'])} to {_mw(e['after_mw'])} ({e['delta_mw']:+,.0f} MW)."


def card_url(site_url: str, name: str) -> str:
    return f"{site_url.rstrip('/')}/?ss={urllib.parse.quote(name)}"


def atom(changes: dict, site_url: str, updated: str) -> str:
    """changes from latest_changes(); updated is an ISO timestamp (the build time)."""
    by_station: dict[str, list[dict]] = {}
    for e in changes.get("events", []):
        by_station.setdefault(e["name"], []).append(e)
    site = site_url.rstrip("/")
    latest = changes.get("latest") or ""
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<feed xmlns="http://www.w3.org/2005/Atom">',
           "<title>CTUIL substation margin changes (India)</title>",
           f'<link href="{escape(site)}/data/feed.xml" rel="self"/>',
           f'<link href="{escape(site)}/"/>',
           f"<id>{escape(site)}/data/feed.xml</id>",
           f"<updated>{escape(updated)}</updated>",
           "<author><name>renewables-globe</name></author>"]
    for name, evs in by_station.items():
        first = evs[0]
        lines = [describe(e) for e in evs]
        src = first.get("url") or ""
        page = f", page {first['page']}" if first.get("page") else ""
        body = " ".join(lines) + f" Source: CTUIL declaration of {first['as_of']}{page}: {src}. Indicative only; CTUIL decides on application."
        out += ["<entry>",
                f"<title>{escape(first['display_name'])}: {escape(lines[0])}</title>",
                f'<link href="{escape(card_url(site, name), {chr(34): "&quot;"})}"/>',
                f"<id>{escape(site)}/ss/{escape(urllib.parse.quote(name))}/{escape(latest)}</id>",
                f"<updated>{escape(latest)}T00:00:00Z</updated>",
                f"<summary>{escape(body)}</summary>",
                "</entry>"]
    out.append("</feed>")
    return "\n".join(out) + "\n"
