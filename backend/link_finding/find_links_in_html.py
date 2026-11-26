"""Finds every link in an email's HTML - not only the ones you can click.

Looks at:
- every attribute that can hold an address: href, src, action, srcset, background, poster, ping, …
- <base href> - it changes where all relative links go
- <meta http-equiv="refresh"> - an automatic redirect
- CSS url(…) in style="…" and <style>
- script code and onclick="…" / onload="…" (e.g. location='https://…')
- any other attribute that contains "://" or "www." (data-url="…")
- HTML comments - Outlook-only buttons hide in <!--[if mso]> … <![endif]-->
- <iframe srcdoc="…"> - a whole page inside an attribute
- the visible text itself (addresses written but not linked)
The HTML is only read, never run.

find_links_in_html(html, budget) → [(written link, where, link text, notes)]
"where" is a code the page translates: htmlLink, htmlForm, htmlImage, htmlFrame, htmlScript,
htmlRedirect, htmlStyle, htmlComment, htmlOther, text.

Called by:  find_links.py  - HTML parts of the email, .html/.svg attachments
            data_links.py  - HTML inside data: links
            itself         - HTML inside comments and srcdoc="…" (up to MAX_HTML_DEPTH)
Uses:       find_links_in_text.py - for the visible text, scripts and onclick="…"
            tracking_pixel.py     - is a picture an invisible tracking pixel? (note "trackingPixel")
            Python's built-in HTMLParser - reads the HTML tag by tag
"""

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

from email_parsing.limits import MAX_HTML_DEPTH, MAX_TEXT_FOR_LINKS
from link_finding.find_links_in_text import BARE_ADDRESS, WWW_ADDRESS, find_links_in_text
from link_finding.tracking_pixel import is_tracking_pixel

ADDRESS_ATTRIBUTES = {
    "href", "src", "action", "formaction", "data", "poster", "background", "cite", "longdesc",
    "usemap", "codebase", "archive", "manifest", "icon", "profile", "lowsrc", "dynsrc", "xlink:href",
}
LIST_ATTRIBUTES = {"srcset", "imagesrcset"}   # "a.png 1x, b.png 2x"
IMAGE_TAGS = {"img", "image", "picture", "source", "input", "video", "audio", "track"}
FRAME_TAGS = {"iframe", "frame", "object", "embed", "applet", "portal"}
LINE_BREAK_TAGS = {"br", "p", "div", "tr", "li", "td", "table", "h1", "h2", "h3", "h4", "h5", "h6", "hr"}

CSS_URL = re.compile(r"url\(\s*['\"]?([^'\")\s]+)", re.IGNORECASE)
REFRESH_URL = re.compile(r"url\s*=\s*['\"]?([^'\"\s;]+)", re.IGNORECASE)
HAS_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:")


def find_links_in_html(html: str, budget=None, depth: int = 0, forced_where: str | None = None) -> list[tuple]:
    collector = LinkCollector()
    try:
        collector.feed(html[:MAX_TEXT_FOR_LINKS])
        collector.close()
    except Exception:
        pass  # very broken HTML: keep what was found so far

    results = []
    for item in collector.attribute_links:
        link = resolve(item["written"], collector.base)
        if link:
            results.append((link, forced_where or item["where"], item["text"], frozenset(item["notes"])))

    for code, where in collector.code_pieces:
        for link, notes in find_links_in_text(code, None):
            results.append((link, forced_where or where, None, notes))

    for link, notes in find_links_in_text("".join(collector.visible_text), budget):
        results.append((link, forced_where or "text", None, notes))

    if depth < MAX_HTML_DEPTH:
        for inner_html, where in collector.inner_html:
            results += find_links_in_html(inner_html, budget, depth + 1, forced_where or where)
    return results


def resolve(written: str, base: str | None) -> str | None:
    """Relative links ("page.html") only lead somewhere when the HTML has a <base href>."""
    link = written.strip()
    if not link or link.startswith("#") or link.lower().startswith(("cid:", "about:")):
        return None
    if HAS_SCHEME.match(link) or link.startswith(("//", "\\\\")):
        return link
    if base:
        return urljoin(base, link)
    if WWW_ADDRESS.fullmatch(link) or BARE_ADDRESS.fullmatch(link):
        return link  # href="evil.com/login" - not a real link in a browser, but shown anyway
    return None


def where_for(tag: str, attribute: str) -> str:
    if tag in ("a", "area") and attribute in ("href", "xlink:href"):
        return "htmlLink"
    if attribute in ("action", "formaction"):
        return "htmlForm"
    if tag in IMAGE_TAGS or attribute in ("background", "poster", "lowsrc", "dynsrc", "srcset", "imagesrcset"):
        return "htmlImage"
    if tag in FRAME_TAGS:
        return "htmlFrame"
    if tag == "script":
        return "htmlScript"
    return "htmlOther"


class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)  # &amp; &#116; … become real characters
        self.base = None
        self.attribute_links = []   # {"written", "where", "text", "notes"}
        self.code_pieces = []       # (script / style / onclick text, where)
        self.inner_html = []        # (HTML inside a comment or srcdoc, where)
        self.visible_text = []
        self.inside = None          # "script" or "style" while inside one
        self.open_link = None       # (the <a>'s link record, where its text starts)

    def add(self, written, where):
        record = {"written": written, "where": where, "text": None, "notes": set()}
        self.attribute_links.append(record)
        return record

    def handle_starttag(self, tag, attrs):
        values = {name: value for name, value in attrs if value is not None}
        link_record = None
        first_new_record = len(self.attribute_links)

        if tag == "base" and "href" in values and self.base is None:
            base = values["href"].strip()
            if HAS_SCHEME.match(base) or base.startswith("//"):
                self.base = base if not base.startswith("//") else "https:" + base

        is_refresh = tag == "meta" and values.get("http-equiv", "").lower() == "refresh"
        if is_refresh:
            match = REFRESH_URL.search(values.get("content", ""))
            if match:
                self.add(match.group(1), "htmlRedirect")

        for name, value in values.items():
            if name == "xmlns" or name.startswith("xmlns:"):
                continue  # "http://www.w3.org/2000/svg" names the file format - it's not a link
            if name in ADDRESS_ATTRIBUTES:
                record = self.add(value, where_for(tag, name))
                if tag in ("a", "area") and name in ("href", "xlink:href"):
                    link_record = record
            elif name in LIST_ATTRIBUTES:
                for candidate in value.split(","):
                    if candidate.strip():
                        self.add(candidate.split()[0], "htmlImage")
            elif name == "ping":
                for candidate in value.split():
                    self.add(candidate, "htmlOther")
            elif name.startswith("on"):
                self.code_pieces.append((value, "htmlScript"))
            elif name == "style":
                for match in CSS_URL.finditer(value):
                    self.add(match.group(1), "htmlStyle")
            elif name == "srcdoc":
                self.inner_html.append((value, "htmlFrame"))
            elif name != "content" and ("://" in value or "www." in value.lower()):
                self.code_pieces.append((value, "htmlOther"))
            elif name == "content" and tag == "meta" and "://" in value and not is_refresh:
                self.code_pieces.append((value, "htmlOther"))

        # An invisible picture that reports "the email was opened" → note on its address.
        if tag in ("img", "image") and is_tracking_pixel(values):  # → tracking_pixel.py
            for record in self.attribute_links[first_new_record:]:
                record["notes"].add("trackingPixel")

        if tag == "a":
            self.open_link = (link_record, len(self.visible_text))
        if tag in ("script", "style"):
            self.inside = tag
        if tag in LINE_BREAK_TAGS:
            self.visible_text.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.inside = None
        if tag == "a" and self.open_link:
            record, text_start = self.open_link
            if record is not None:
                text = "".join(self.visible_text[text_start:]).strip()
                record["text"] = re.sub(r"\s+", " ", text)[:200] or None
            self.open_link = None
        if tag in LINE_BREAK_TAGS:
            self.visible_text.append("\n")

    def handle_data(self, data):
        if self.inside == "script":
            self.code_pieces.append((data, "htmlScript"))
        elif self.inside == "style":
            for match in CSS_URL.finditer(data):
                self.add(match.group(1), "htmlStyle")
            self.code_pieces.append((data, "htmlStyle"))
        else:
            self.visible_text.append(data)

    def handle_comment(self, data):
        self.inner_html.append((data, "htmlComment"))
