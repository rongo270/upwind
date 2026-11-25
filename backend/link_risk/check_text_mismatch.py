"""Check: the link SHOWS one site but really goes to ANOTHER owner.

  text "https://www.mybank.com/login" → goes to real-target.example     → textShowsOtherSite (strong)
Owners are compared, not full names: "www.paypal.com" shown, "paypal.com" real → same owner, fine.
Worst cases handled:
  - the link hides a redirect that leads to the shown site → fine (it's just a wrapper)
  - newsletters send clicks through a tracking service (Mailchimp, SendGrid …, data/click_tracking.txt)
    → only a weak note "clickTracking", not "shows another site"

Called by:  score_links.py
Uses:       owner_domain.py, risk_lists.py, ../link_finding/find_links_in_text.py + real_address.py
"""

from link_finding.find_links_in_text import find_links_in_text
from link_finding.real_address import read_real_address
from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import finding
from pathlib import Path

from risk_common.risk_lists import ends_with_any, read_list

LINK_DATA = Path(__file__).parent / "data"

WEB = ("http", "https")


def check_text_mismatch(link: dict, context) -> list[dict]:
    if not link["linkTexts"] or link["scheme"] not in WEB or not link.get("hostAscii"):
        return []
    real_owner = owner_of(link["hostAscii"])
    allowed_owners = {real_owner} | {owner_of(inner["hostAscii"]) for inner in context.hidden_inside(link)}

    for text in link["linkTexts"]:
        for written, _notes in find_links_in_text(text, None):
            shown = read_real_address(written)
            if not shown or shown.scheme not in WEB or not shown.host_ascii:
                continue
            if owner_of(shown.host_ascii) in allowed_owners:
                continue
            tracking = ends_with_any(link["hostAscii"], read_list(LINK_DATA / "click_tracking.txt"))
            if tracking:
                return [finding("clickTracking", "weak", service=tracking)]
            return [finding("textShowsOtherSite", "strong", shown=shown.host, real=link["host"])]
    return []


def owner_of(host: str | None) -> str | None:
    if not host:
        return None
    parts = owner_parts(host)
    return parts.owner if parts else host.lower()
