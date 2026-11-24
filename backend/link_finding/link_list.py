"""Collects the links found everywhere in an email into one list.

- The same real address found in several places is ONE link that remembers every place.
- Each link is read like a browser reads it (real_address.py).
- Links hidden inside it are found and added too (redirects, data: pages, javascript: code),
  each marked "hiddenInside" — up to MAX_UNWRAP_DEPTH levels deep.
- At most MAX_LINKS different links.

Called by:  find_links.py — creates one LinkList per email, then calls .add() for every link it finds
Uses:       real_address.py       — reads every link like a browser (read_real_address)
            unwrap_redirects.py   — links hidden inside http/https links (find_hidden_links)
            data_links.py         — links inside data: pages (links_inside_data_link)
            find_links_in_text.py — links inside javascript: code, and the text shown on a link
            url_extract_finder.py — the URLExtract budget for this email (UrlExtractBudget)

Each link in the list:
  {"url":       as written in the email (cut to MAX_LINK_CHARS)
   "realUrl":   where it really goes
   "scheme", "host" (readable), "hostAscii" (what the browser really asks for),
   "foundIn":   [{"where": "htmlLink", "inFile": "invoice.html" | None, "detail": "List-Unsubscribe" | None}]
   "linkTexts": the text shown on the link (HTML links)
   "insideOf":  the link it was hidden in, or None
   "notes":     ["ipAddress", "otherAlphabet", …]}
"""

from email_parsing.limits import MAX_HTML_DEPTH, MAX_LINK_CHARS, MAX_LINKS, MAX_UNWRAP_DEPTH
from link_finding.data_links import links_inside_data_link
from link_finding.find_links_in_text import find_links_in_text
from link_finding.real_address import read_real_address
from link_finding.unwrap_redirects import find_hidden_links
from link_finding.url_extract_finder import UrlExtractBudget


class LinkList:
    def __init__(self, warnings):
        self.warnings = warnings
        self.budget = UrlExtractBudget()
        self._links = {}  # real address → link

    def add(self, written, where, in_file=None, detail=None, link_text=None, notes=(),
            inside_of=None, depth=0):
        real = read_real_address(written)  # → real_address.py: where does it REALLY go?
        if real is None:
            return

        link = self._links.get(real.url)
        is_new = link is None
        if is_new:
            if len(self._links) >= MAX_LINKS:
                self.warnings.add("tooManyLinks")
                return
            link = {
                "url": cut(written.strip()),
                "realUrl": cut(real.url),
                "scheme": real.scheme,
                "host": real.host,
                "hostAscii": real.host_ascii,
                "foundIn": [],
                "linkTexts": [],
                "insideOf": None,
                "notes": set(),
            }
            self._links[real.url] = link

        place = {"where": where, "inFile": in_file, "detail": detail}
        if place not in link["foundIn"] and len(link["foundIn"]) < 10:
            link["foundIn"].append(place)
        link["notes"].update(real.notes, notes)
        if inside_of:
            link["notes"].add("hiddenInside")
            link["insideOf"] = link["insideOf"] or cut(inside_of)
        if link_text and link_text not in link["linkTexts"] and len(link["linkTexts"]) < 3:
            link["linkTexts"].append(link_text)
            if text_shows_other_site(link_text, real):
                link["notes"].add("textShowsOtherSite")

        if is_new and depth < MAX_UNWRAP_DEPTH:
            hidden = self.hidden_links(real, depth)
            if hidden:
                link["notes"].add("wrapper")
            for inner in hidden:
                self.add(inner, where, in_file, detail, inside_of=real.url, depth=depth + 1)

    def hidden_links(self, real, depth) -> list[str]:
        if real.scheme in ("http", "https"):
            return find_hidden_links(real)  # → unwrap_redirects.py
        if real.scheme == "data":
            return links_inside_data_link(real.url, self.budget, html_depth=MAX_HTML_DEPTH - 1)  # → data_links.py
        if real.scheme in ("javascript", "vbscript"):
            code = real.url[len(real.scheme) + 1:]
            return [link for link, _notes in find_links_in_text(code, None)]  # → find_links_in_text.py
        return []

    def as_list(self) -> list[dict]:
        return [{**link, "notes": sorted(link["notes"])} for link in self._links.values()]


def text_shows_other_site(link_text: str, real) -> bool:
    """The link SAYS "www.mybank.com" but really goes to evil.com."""
    if "." not in link_text or not real.host_ascii:
        return False
    for shown, _notes in find_links_in_text(link_text, None):
        shown_address = read_real_address(shown)
        if shown_address and shown_address.host_ascii and shown_address.host_ascii != real.host_ascii:
            return True
    return False


def cut(text: str) -> str:
    return text if len(text) <= MAX_LINK_CHARS else text[:MAX_LINK_CHARS] + "…"
