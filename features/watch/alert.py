"""The alert email for one person's watched substations, rendered as text. Nothing here sends mail:
sending needs a sender (provider, address) and sign-in, which wait on Vivek (docs/decisions)."""
from __future__ import annotations

from email.message import EmailMessage

from .feed import card_url, describe


def render_alert(changes: dict, watched: list[str], site_url: str) -> dict | None:
    """Subject and plain-text body for the watched substations that changed, or None if none did."""
    want = set(watched)
    evs = [e for e in changes.get("events", []) if e["name"] in want]
    if not evs:
        return None
    names = []
    for e in evs:
        if e["display_name"] not in names:
            names.append(e["display_name"])
    subject = (f"CTUIL margins changed at {names[0]}" if len(names) == 1
               else f"CTUIL margins changed at {len(names)} substations you watch")
    lines = [f"CTUIL published a declaration dated {changes['latest']} (previous: {changes['previous']}).", ""]
    for n in names:
        mine = [e for e in evs if e["display_name"] == n]
        lines.append(n)
        lines += [f"  - {describe(e)}" for e in mine]
        page = f", page {mine[0]['page']}" if mine[0].get("page") else ""
        lines.append(f"  Source PDF{page}: {mine[0].get('url') or 'not available'}")
        lines.append(f"  Card: {card_url(site_url, mine[0]['name'])}")
        lines.append("")
    lines += ["Figures are indicative and copied from CTUIL's PDF; CTUIL decides on each application.",
              "You get this because you watch these substations. Unwatch on the card to stop."]
    return {"subject": subject, "text": "\n".join(lines) + "\n", "substations": names}


def to_eml(msg: dict, to: str, sender: str) -> bytes:
    """An .eml file for a test alert (opened in a mail app to check the layout)."""
    m = EmailMessage()
    m["Subject"], m["To"], m["From"] = msg["subject"], to, sender
    m.set_content(msg["text"])
    return bytes(m)
