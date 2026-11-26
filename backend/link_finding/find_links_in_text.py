"""Finds links written in plain text (message text, text attachments, script code, …).

Several finders run together and their results are merged - a link missed by one is caught
by another (we prefer finding too much over missing a link):
  1. links with a scheme:  https://…  http://[2001:db8::1]/  http://3232235777/  ftp://  any://
  2. mailto: links
  3. www.… addresses (any ending)
  4. IP addresses without a scheme: 192.168.4.20/login
  5. addresses without a scheme: paypal-secure.com/login, пример.рф/вход
     (only when the ending is real - tld_list.py - so "report.pdf" is not a link)
  6. URLExtract - a second opinion on 5 (url_extract_finder.py)
  7. links split over two lines inside <…>
Before searching, invisible characters are removed ("pay​pal.com" → "paypal.com").
Then the text is searched once more with "defanged" writing fixed (hxxp → http, [.] → .).

find_links_in_text(text, budget) → [(written link, notes)]

Called by:  find_links.py         - text parts of the email, text attachments, pasted text
            find_links_in_html.py - the visible text of HTML, scripts, onclick="…"
            link_list.py          - javascript: links, and the text shown on a link
            data_links.py         - text inside data: links
Uses:       tld_list.py           - is this a real web-address ending? (finder 5)
            url_extract_finder.py - URLExtract (finder 6)
"""

import bisect
import ipaddress
import re

from email_parsing.limits import MAX_TEXT_FOR_LINKS
from link_finding.tld_list import is_real_ending
from link_finding.url_extract_finder import find_with_urlextract

LINK_CHARS = r"[^\s<>\"'`]"

SCHEME_LINK = re.compile(r"(?<![A-Za-z0-9+.\-])[A-Za-z][A-Za-z0-9+.\-]{0,30}://" + LINK_CHARS + "+")
MAILTO_LINK = re.compile(r"(?<![\w.\-])mailto:" + LINK_CHARS + "+", re.IGNORECASE)
WWW_ADDRESS = re.compile(r"(?<![\w@.\-/:%])www\.[\w\-.]+(?::\d{1,5})?(?:[/?#]" + LINK_CHARS + "*)?", re.IGNORECASE)
IPV4_ADDRESS = re.compile(r"(?<![\w.\-/:%])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])(?::\d{1,5})?(?:[/?#]" + LINK_CHARS + "*)?")
BARE_ADDRESS = re.compile(r"(?<![\w@.\-/:%])((?:[\w\-]{1,63}\.)+([\w\-]{2,63}))\.?(?::\d{1,5})?(?:[/?#]" + LINK_CHARS + "*)?")
SPLIT_IN_BRACKETS = re.compile(r"<((?:https?|ftp)://[^<>]{1,4000})>", re.IGNORECASE)

INVISIBLE = re.compile("[­᠎​-‏‪-‮⁠-⁤⁦-⁩﻿]")
DEFANG_MARKS = re.compile(r"hxxp|\[\.\]|\(\.\)|\{\.\}|\[dot\]|\(dot\)|\[:\]|\[://\]", re.IGNORECASE)

TRAILING_JUNK = ".,;:!?'\"*"
BRACKETS = {")": "(", "]": "[", "}": "{", ">": "<"}


def find_links_in_text(text: str, budget=None) -> list[tuple[str, frozenset]]:
    """Returns the links in the order they appear in the text."""
    text = text[:MAX_TEXT_FOR_LINKS]
    cleaned, removed_at = remove_invisible(text)
    has_defanged = DEFANG_MARKS.search(cleaned) is not None

    found = {}  # link → (first position, notes)
    for link, start, end in run_all_finders(cleaned, budget):
        if has_defanged and DEFANG_MARKS.search(link):
            continue  # "hxxps://evil[.]com" itself is not a link - its fixed form is added below
        position, notes = found.setdefault(link, (start, set()))
        if removed_at and had_removed_inside(removed_at, start, end):
            notes.add("hiddenCharacters")

    if has_defanged:
        for link, start, _end in run_all_finders(refang(cleaned), None):
            if link not in found:
                found[link] = (start, {"defanged"})

    in_order = sorted(found.items(), key=lambda item: item[1][0])
    return [(link, frozenset(notes)) for link, (_position, notes) in in_order]


def find_link_positions(text: str) -> list[tuple[int, int, str]]:
    """Where each link is in the text: [(start, end, written link)], in order, never overlapping.
    Used by ../reader_view/text_to_html.py to mark the links of a plain-text email."""
    text = text[:MAX_TEXT_FOR_LINKS]
    spans = sorted(((start, -end, link) for link, start, end in run_all_finders(text, None)))
    positions, last_end = [], 0
    for start, negative_end, link in spans:
        end = -negative_end
        if start >= last_end and end > start:
            positions.append((start, end, link))
            last_end = end
    return positions


def run_all_finders(text: str, budget):
    """Yields (link, start, end)."""
    covered_starts, covered_ends = [], []

    def inside_a_full_link(position):
        index = bisect.bisect_right(covered_starts, position) - 1
        return index >= 0 and position < covered_ends[index]

    # 7. <https://long-link.example/a/
    #     b/c>   → the line break is not part of the link: join the pieces
    joined_at = {}
    for match in SPLIT_IN_BRACKETS.finditer(text):
        if re.search(r"\s", match.group(1)):
            joined_at[match.start(1)] = (re.sub(r"\s+", "", match.group(1)), match.end(1))

    # 1-2. Links with a scheme - found first; the other finders skip what's inside them.
    full_links = []
    for pattern in (SCHEME_LINK, MAILTO_LINK):
        for match in pattern.finditer(text):
            link = trim_end(match.group())
            end = match.start() + len(link)
            joined = joined_at.get(match.start())
            if joined and joined[0].startswith(link):
                link, end = joined  # the whole link, not just its first line
            full_links.append((match.start(), end, link))
    full_links.sort()
    for start, end, link in full_links:
        covered_starts.append(start)
        covered_ends.append(end)
        yield link, start, end

    # 3-5. Addresses without a scheme.
    for pattern in (WWW_ADDRESS, IPV4_ADDRESS, BARE_ADDRESS):
        for match in pattern.finditer(text):
            if inside_a_full_link(match.start()):
                continue
            if pattern is IPV4_ADDRESS and not is_ipv4(match.group().split(":")[0].split("/")[0]):
                continue
            if pattern is BARE_ADDRESS and not is_real_ending(match.group(2)):
                continue
            link = trim_end(match.group())
            yield link, match.start(), match.start() + len(link)

    # 6. URLExtract - second opinion.
    for link, start, end in find_with_urlextract(text, budget):
        if not inside_a_full_link(start):
            yield trim_end(link), start, end


def trim_end(link: str) -> str:
    """Removes what's after a link but not part of it: "(see https://x.com/a)." → https://x.com/a"""
    while link:
        last = link[-1]
        if last in TRAILING_JUNK:
            link = link[:-1]
        elif last in BRACKETS and link.count(last) > link.count(BRACKETS[last]):
            link = link[:-1]  # a closing bracket without its opening one
        else:
            break
    return link


def remove_invisible(text: str) -> tuple[str, list[int]]:
    """Returns the text without invisible characters, and where (in the new text) they were."""
    if not INVISIBLE.search(text):
        return text, []
    pieces, removed_at, kept = [], [], 0
    last_end = 0
    for match in INVISIBLE.finditer(text):
        piece = text[last_end:match.start()]
        pieces.append(piece)
        kept += len(piece)
        removed_at.append(kept)
        last_end = match.end()
    pieces.append(text[last_end:])
    return "".join(pieces), removed_at


def had_removed_inside(removed_at: list[int], start: int, end: int) -> bool:
    index = bisect.bisect_right(removed_at, start)
    return index < len(removed_at) and removed_at[index] < end


def refang(text: str) -> str:
    text = re.sub(r"\bhxxp(s?)", r"http\1", text, flags=re.IGNORECASE)
    text = re.sub(r"\[\.\]|\(\.\)|\{\.\}|\[dot\]|\(dot\)", ".", text, flags=re.IGNORECASE)
    return text.replace("[://]", "://").replace("[:]", ":")


def is_ipv4(text: str) -> bool:
    try:
        ipaddress.IPv4Address(text)
        return True
    except ValueError:
        return False
