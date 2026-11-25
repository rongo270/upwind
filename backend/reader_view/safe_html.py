"""Makes a SAFE copy of an email's HTML for the reader view: it looks the same, but nothing in it
can run, load from the internet, or be clicked.

How: the HTML is read tag by tag and written out again, keeping ONLY what is on the allow-lists
below. Anything not on a list is dropped — so tricks we have never heard of are dropped too.
- scripts, frames, templates: removed with everything inside them
- any other tag that is not on the list (svg, object, meta, base, …): the tag is removed, its text stays
- comments: removed
- every on…="code" attribute, and every attribute not on the list: removed
- links (<a href>, <form action>): the address is removed, so they can't be opened. Instead
  data-link="N" points to link number N in our Links list — the page shows it on hover.
- pictures from the internet: replaced by an empty grey box (never loaded — no tracking pixel fires);
  a tracking pixel gets its own mark, so the page can show a visible badge where it hides
- pictures inside the email (cid:, small data:image): kept
- CSS: cleaned by clean_css.py
- form fields: shown, but disabled
- all text and attribute values are escaped again, so nothing can break out of its place
The page then shows this copy inside a locked frame (no scripts, no internet) — a second wall.

make_safe_html(html, link_number, inline_images) → safe HTML text
  link_number(written link) → its number in the Links list, or None

Called by:  make_reader_view.py
Uses:       clean_css.py, inline_images.py (content_id_key),
            ../link_finding/find_links_in_html.py (resolve — the same <base> rules as when finding links),
            ../link_finding/tracking_pixel.py (is_tracking_pixel)
"""

import html as html_escaping
import re
from html.parser import HTMLParser
from urllib.parse import unquote

from email_parsing.limits import MAX_INLINE_IMAGE_BYTES, MAX_READER_VIEW_CHARS
from link_finding.find_links_in_html import resolve
from link_finding.tracking_pixel import is_tracking_pixel
from reader_view.clean_css import clean_css
from reader_view.inline_images import content_id_key

KEEP_TAGS = {
    "a", "abbr", "address", "article", "aside", "b", "bdi", "bdo", "big", "blockquote", "br", "button",
    "caption", "center", "cite", "code", "col", "colgroup", "dd", "del", "details", "dfn", "div", "dl",
    "dt", "em", "fieldset", "figcaption", "figure", "font", "footer", "form", "h1", "h2", "h3", "h4",
    "h5", "h6", "header", "hr", "i", "img", "input", "ins", "kbd", "label", "legend", "li", "main",
    "mark", "nav", "ol", "option", "p", "pre", "q", "s", "samp", "section", "select", "small", "span",
    "strike", "strong", "style", "sub", "summary", "sup", "table", "tbody", "td", "textarea", "tfoot",
    "th", "thead", "time", "tr", "tt", "u", "ul", "var", "wbr",
}
VOID_TAGS = {"br", "hr", "img", "input", "col", "wbr"}
# Every HTML tag that never has a closing tag (kept or not) — so we never wait for one.
ALL_VOID_TAGS = VOID_TAGS | {"area", "base", "embed", "frame", "keygen", "link", "meta", "param", "source", "track"}
# Removed together with everything inside them — only tags whose inside a browser never shows
# either. (For <svg>, <math>, <noscript>, <object>… a browser DOES show the text inside, so only
# the tag itself is removed — otherwise one unclosed <math> could blank out the rest of the email.)
DROP_WITH_CONTENT = {
    "script", "template", "title", "iframe", "frame", "frameset", "noembed", "noframes",
    "xmp", "plaintext", "audio", "video", "canvas",
}
RENAMED_TAGS = {"body": "div"}  # keeps the body's background colour

KEEP_ATTRIBUTES = {
    "style", "class", "id", "dir", "lang", "title", "align", "valign", "width", "height", "bgcolor",
    "color", "face", "size", "border", "cellpadding", "cellspacing", "colspan", "rowspan", "nowrap",
    "hspace", "vspace", "alt", "start", "reversed", "span", "scope", "headers", "abbr", "datetime",
    "frame", "rules", "summary", "clear", "compact", "type", "value", "placeholder", "name", "checked",
    "selected", "for", "label", "rows", "cols", "maxlength", "multiple", "open", "role",
}
SAFE_INPUT_TYPES = {"text", "password", "email", "checkbox", "radio", "button", "submit", "reset",
                    "number", "tel", "search", "url", "date", "hidden"}
FORM_FIELDS = {"input", "button", "select", "textarea"}
SAFE_DATA_IMAGE = re.compile(r"^data:image/(?:png|jpe?g|gif|webp|bmp);base64,[A-Za-z0-9+/=\s]+$", re.IGNORECASE)


def make_safe_html(html: str, link_number, inline_images: dict) -> str:
    writer = SafeHtmlWriter(link_number, inline_images)
    try:
        writer.feed(html)
        writer.close()
    except Exception:
        pass  # very broken HTML: keep what was written so far
    return writer.result()


class SafeHtmlWriter(HTMLParser):
    def __init__(self, link_number, inline_images):
        super().__init__(convert_charrefs=True)
        self.link_number = link_number
        self.inline_images = inline_images
        self.pieces = []
        self.size = 0
        self.dropping = []        # tags being removed with their content (a stack)
        self.inside_style = False
        self.base = None          # <base href> — relative links are read against it

    # ---------- writing out ----------

    def write(self, text: str):
        if self.size < MAX_READER_VIEW_CHARS:
            self.pieces.append(text)
            self.size += len(text)

    def result(self) -> str:
        return "".join(self.pieces)

    # ---------- tags ----------

    def handle_starttag(self, tag, attrs):
        if self.dropping:
            if tag == self.dropping[-1] and tag not in ALL_VOID_TAGS:
                self.dropping.append(tag)  # the same tag nested inside itself
            return
        if tag == "base":
            href = dict(attrs).get("href")
            if href and self.base is None:
                self.base = href.strip()
            return
        if tag in DROP_WITH_CONTENT:
            if tag not in ALL_VOID_TAGS:
                self.dropping.append(tag)
            return

        tag = RENAMED_TAGS.get(tag, tag)
        if tag not in KEEP_TAGS:
            return  # the tag goes, its text stays (e.g. <html>, <o:p>, unknown tags)

        if tag == "img":
            self.write_image(attrs)
            return
        if tag == "style":
            self.inside_style = True
            self.write("<style>")
            return

        kept = self.keep_attributes(tag, attrs)
        self.add_link_marks(tag, attrs, kept)
        if tag in FORM_FIELDS:
            kept.append(("disabled", "disabled"))
        self.write("<" + tag + "".join(f' {name}="{escape(value)}"' for name, value in kept) + ">")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ALL_VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.dropping:
            if tag == self.dropping[-1]:
                self.dropping.pop()
            return
        if tag == "style" and self.inside_style:
            self.inside_style = False
            self.write("</style>")
            return
        tag = RENAMED_TAGS.get(tag, tag)
        if tag in KEEP_TAGS and tag not in VOID_TAGS and tag not in ("img", "style"):
            self.write(f"</{tag}>")

    def handle_data(self, data):
        if self.dropping:
            return
        if self.inside_style:
            self.write(clean_css(data))
        else:
            self.write(escape(data))

    # Comments, <!DOCTYPE>, <?…?>: dropped (nothing to write).

    # ---------- attributes ----------

    def keep_attributes(self, tag, attrs) -> list[tuple[str, str]]:
        kept = []
        for name, value in attrs:
            if value is None or name not in KEEP_ATTRIBUTES:
                continue
            if "javascript:" in value.lower() or "vbscript:" in value.lower():
                continue
            if name == "style":
                value = clean_css(value)
                if not value:
                    continue
            if name == "type" and tag == "input" and value.lower() not in SAFE_INPUT_TYPES:
                value = "text"
            kept.append((name, value))
        return kept

    def add_link_marks(self, tag, attrs, kept):
        """<a href> and <form action>: no address, but a mark the page can show on hover."""
        values = dict(attrs)
        written = values.get("href") if tag == "a" else values.get("action") if tag == "form" else None
        if written is None:
            return
        kept.append(("data-has-link", "1"))
        kept.append(("tabindex", "0"))  # can be reached with the keyboard, to show the box
        resolved = resolve(written, self.base)
        number = self.link_number(resolved) if resolved else None
        if number is not None:
            kept.append(("data-link", str(number)))

    def write_image(self, attrs):
        values = {name: value for name, value in attrs if value is not None}
        source = values.get("src", "").strip()
        picture = None
        if source.lower().startswith("cid:"):
            picture = self.inline_images.get(content_id_key(unquote(source)))
        elif SAFE_DATA_IMAGE.match(source) and len(source) <= MAX_INLINE_IMAGE_BYTES * 2:
            picture = source

        kept = self.keep_attributes("img", attrs)
        if picture:
            self.write(f'<img src="{escape(picture)}"' + "".join(f' {n}="{escape(v)}"' for n, v in kept) + ">")
            return

        # A picture from the internet is never loaded. data-picture + data-link="N" let the page
        # show where it would load from (hover / click), like a link.
        resolved = resolve(source, self.base) if source else None
        number = self.link_number(resolved) if resolved else None
        marks = f' data-picture="1" data-link="{number}"' if number is not None else ""

        if is_tracking_pixel(values):  # → ../link_finding/tracking_pixel.py
            # Invisible on purpose — the page puts a visible "tracking pixel" badge here.
            self.write(f'<span class="md-tracking-pixel"{marks}></span>')
            return

        # A normal picture: an empty grey box of the same size (the page puts a 🖼 in it).
        size = ""
        for name in ("width", "height"):
            number = values.get(name, "").strip().rstrip("px")
            if number.isdigit():
                size += f"{name}:{min(int(number), 800)}px;"
        alt = values.get("alt", "")
        self.write(f'<span class="md-blocked-image"{marks} style="{escape(size)}" title="{escape(alt)}"></span>')


def escape(text: str) -> str:
    return html_escaping.escape(text, quote=True)
