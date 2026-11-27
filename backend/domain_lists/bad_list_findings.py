"""THE RULE: what it means when a web address is on the list of known bad sites (Ron's choice).
Shared by the link check and the sender check, so links and senders are judged alike.

  onBadList            on the list → Very High by itself (a smoking gun - ../risk_common/risk_levels.py)
                       also ONE PAGE under a well-known site (my-page.weebly.com, my-blog.blogspot.sn):
                       the platform is known, the page isn't
  onBadListKnownSite   the WHOLE SITE is on the list (shop.example / www.shop.example), and it is fairly well
                       known (Tranco 100,001 - 1,000,000): maybe a real shop that was hacked and cleaned since
                       → High (a strong sign). The refresh writes the rank only on those lines
                       (build_domain_list.py). Measured 27/11/2026: 268 of 391,742 bad names (0.1%).
  (a top-100,000 site itself is never on the list - build_domain_list.py drops it)
Each reason names the list and its date: "on a list of known bad sites (Phishing.Database, 27/11/2026)",
and the listed name DEFANGED (evil[.]example) - a known bad site never turns into a link where it is pasted.

  bad_list_findings(host) → [finding] or []

Called by:  ../link_risk/check_bad_list.py, ../sender_risk/check_sender_domain.py
Uses:       look_up_domain.py, download_sources.py (BAD_LIST_NAME), ../risk_common/risk_levels.py, ../cli/defang.py
"""

from cli.defang import defang_url
from domain_lists.download_sources import BAD_LIST_NAME
from domain_lists.look_up_domain import list_date, look_up
from risk_common.risk_levels import finding


def bad_list_findings(host: str | None) -> list[dict]:
    listing = look_up(host or "")
    if listing is None:
        return []
    values = {"name": defang_url(listing.bad_name), "source": BAD_LIST_NAME, "date": list_date() or ""}
    if listing.known_site_rank is not None:
        return [finding("onBadListKnownSite", "strong", rank=f"{listing.known_site_rank:,}", **values)]
    return [finding("onBadList", "strong", **values)]
