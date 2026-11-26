"""Cleans an email's CSS (design code) for the reader view: keeps the look, removes the danger.

Removed: everything that could load something from the internet or run code -
  url(…) (background pictures, fonts - a tracking pixel can hide here too), @import,
  expression(…), behavior:, -moz-binding, javascript:, image-set(…)
FIRST, CSS codes are decoded the way a browser decodes them, and comments are removed -
so tricks like  u\\72l(  (\\72 is the code for "r") or  ur/**/l(  can't hide a "url(".

Called by:  safe_html.py - for style="…" attributes and <style> blocks
Uses:       nothing of ours
"""

import re

CSS_CODE = re.compile(r"\\([0-9a-fA-F]{1,6})\s?|\\(.)", re.DOTALL)
URL_FUNCTION = re.compile(r"url\s*\([^)]*\)?", re.IGNORECASE)
IMPORT_RULE = re.compile(r"@import[^;]*;?", re.IGNORECASE)
DANGEROUS_WORDS = re.compile(
    r"expression|behavior|-moz-binding|javascript:|vbscript:|image-set|progid|src\s*\(", re.IGNORECASE
)


def clean_css(css: str) -> str:
    css = decode_css_codes(css)
    css = css.replace("\\", "").replace("<", "")
    css = remove_comments(css)
    css = URL_FUNCTION.sub("none", css)
    css = IMPORT_RULE.sub("", css)
    css = DANGEROUS_WORDS.sub("", css)
    return css.strip()


def decode_css_codes(css: str) -> str:
    """\\72 → r,  \\000072 → r,  \\: → :  (like a browser reads them)."""
    def decode(match):
        if match.group(1):
            number = int(match.group(1), 16)
            return chr(number) if 0 < number <= 0x10FFFF and not 0xD800 <= number <= 0xDFFF else ""
        return match.group(2)
    return CSS_CODE.sub(decode, css)


def remove_comments(css: str) -> str:
    """Removes /* … */ completely - done by hand so a missing */ can't make it slow."""
    pieces, position = [], 0
    while True:
        start = css.find("/*", position)
        if start == -1:
            pieces.append(css[position:])
            break
        pieces.append(css[position:start])
        end = css.find("*/", start + 2)
        if end == -1:
            break  # never closed: the rest is a comment
        position = end + 2
    return "".join(pieces)
