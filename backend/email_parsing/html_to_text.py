"""Turns an email's HTML into plain text — used when an email has no plain-text version.

- drops everything that isn't text: scripts, styles, the page title
- keeps line breaks for paragraphs, lines, list items and table rows
- shows where each link really goes:  "Click here [http://evil.example/login]"
  (phishing often shows one address and links to another)
The HTML is only read, never run.
"""

import re
from html.parser import HTMLParser

NOT_TEXT_TAGS = {"script", "style", "title", "noscript", "template"}
LINE_BREAK_TAGS = {
    "br", "p", "div", "tr", "li", "ul", "ol", "table", "blockquote", "hr", "pre",
    "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "header", "footer",
}


def html_to_text(html: str) -> str:
    collector = TextCollector()
    try:
        collector.feed(html)
        collector.close()
        text = "".join(collector.pieces)
    except Exception:  # very broken HTML — fall back to simply removing the tags
        text = re.sub(r"<[^>]*>", " ", html)
    return tidy_spaces(text)


class TextCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)  # turns &amp; &nbsp; … into real characters
        self.pieces = []
        self.inside_not_text = 0
        self.open_links = []  # (href, where the link's text starts)

    def handle_starttag(self, tag, attrs):
        if tag in NOT_TEXT_TAGS:
            self.inside_not_text += 1
        elif tag == "body":
            self.inside_not_text = 0  # in case the <head> was never closed properly
        if tag in LINE_BREAK_TAGS:
            self.pieces.append("\n")
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self.open_links.append((href.strip(), len(self.pieces)))

    def handle_endtag(self, tag):
        if tag in NOT_TEXT_TAGS:
            self.inside_not_text = max(0, self.inside_not_text - 1)
        if tag == "a" and self.open_links:
            href, text_start = self.open_links.pop()
            link_text = "".join(self.pieces[text_start:]).strip()
            if href and href != link_text:
                self.pieces.append(f" [{href}]")
        if tag in LINE_BREAK_TAGS:
            self.pieces.append("\n")

    def handle_data(self, data):
        if not self.inside_not_text:
            self.pieces.append(re.sub(r"\s+", " ", data))


def tidy_spaces(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
