"""Works out where a link REALLY goes - the way a browser reads it, not the way it looks.

Browsers forgive and "fix" many things in a link, and attackers use exactly those to hide
the real website. Python's own URL reader does NOT always agree with browsers, so this file
follows the browser rules (the WHATWG URL standard):
  http://google.com@evil.com       → evil.com     (everything before the last @ is ignored)
  http://evil.com\\@google.com      → evil.com     (a browser treats \\ like /)
  http://3232235777/               → 192.168.1.1  (see browser_ipv4.py)
  http://%65vil.com                → evil.com     (%65 is the letter e)
  http://ｅｖｉｌ．ｃｏｍ             → evil.com     (full-width letters)
  https://пример.рф                → xn--e1afmkfd.xn--p1ai (what the browser really asks for)
  paypal-secure.com/login          → http://paypal-secure.com/login (no scheme written)

read_real_address(written) → RealAddress, or None when it isn't a usable link.

Called by:  link_list.py   - for every link found, and to compare the text shown on a link
Uses:       browser_ipv4.py - IP addresses in disguised forms
            idna            - other-alphabet names → the xn--… form browsers use
"""

import ipaddress
import re
from dataclasses import dataclass, field
from urllib.parse import unquote

import idna

from link_finding.browser_ipv4 import read_browser_ipv4

# Schemes whose links point to a website (they have a host).
WEB_SCHEMES = {"http", "https", "ftp", "ws", "wss", "file"}
DEFAULT_PORTS = {"http": "80", "https": "443", "ftp": "21", "ws": "80", "wss": "443"}

# Schemes that are allowed without "//" after the colon.
OTHER_SCHEMES = {
    "mailto", "tel", "sms", "callto", "javascript", "vbscript", "data", "blob", "about",
    "intent", "market", "itms-services", "search-ms", "ms-msdt", "ms-word", "ms-excel",
    "ms-powerpoint", "skype", "whatsapp", "tg", "viber", "facetime", "geo",
}

SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")
INVISIBLE = re.compile("[­᠎​-‏‪-‮⁠-⁤⁦-⁩﻿]")
TABS_AND_NEWLINES = re.compile(r"[\t\r\n]")
SPACE_AND_CONTROL = "".join(chr(code) for code in range(33))


@dataclass
class RealAddress:
    url: str                 # the full address the browser would really open
    scheme: str              # "https", "mailto", …
    host: str = ""           # the website, readable (may contain other alphabets)
    host_ascii: str = ""     # the website as the browser really asks for it (xn--… for other alphabets)
    notes: set = field(default_factory=set)
    user_part: str = ""      # what was written before an @ ("paypal.com" in paypal.com@evil.xyz)


def read_real_address(written: str) -> RealAddress | None:
    notes = set()
    text = TABS_AND_NEWLINES.sub("", written.strip(SPACE_AND_CONTROL))
    if INVISIBLE.search(text):
        notes.add("hiddenCharacters")
        text = INVISIBLE.sub("", text)
    if not text:
        return None

    if text.startswith(("//", "\\\\")):
        text = "https:" + text  # "//evil.com/x" uses the page's scheme - https in practice

    scheme = written_scheme(text)
    if scheme is None:
        notes.add("noScheme")
        scheme, text = "http", "http://" + text
    rest = text[len(scheme) + 1:]
    scheme = scheme.lower()

    if scheme not in WEB_SCHEMES:
        return read_other_scheme(scheme, text, notes)
    return read_web_address(scheme, rest, notes)


def written_scheme(text: str) -> str | None:
    """"https:" is a scheme. "evil.com:8080/x" and "localhost:3000" are not."""
    match = SCHEME.match(text)
    if not match:
        return None
    name = match.group(1)
    after = text[len(name) + 1:]
    if after.startswith(("/", "\\")) or name.lower() in OTHER_SCHEMES:
        return name
    if "." in name or after[:1].isdigit():
        return None
    return name


def read_web_address(scheme: str, rest: str, notes: set) -> RealAddress | None:
    rest = rest.lstrip("/\\")  # browsers accept any mix of / and \ here

    end = len(rest)
    for stop in "/\\?#":
        found = rest.find(stop)
        if found != -1:
            end = min(end, found)
    authority, after = rest[:end], rest[end:]
    if after.startswith("\\") and "@" in after.split("?")[0]:
        notes.add("disguisedHost")  # http://evil.com\@google.com - Python and browsers disagree

    # In the path, a browser turns \ into / (not in the ?query or #fragment).
    query_start = min([i for i in (after.find("?"), after.find("#")) if i != -1], default=len(after))
    after = after[:query_start].replace("\\", "/") + after[query_start:]

    user_part = ""
    if "@" in authority:
        user_part, authority = authority.rsplit("@", 1)
        if user_part:
            notes.add("atSign")

    host, port = split_port(authority)
    host_ascii, host_readable = read_host(host, notes)
    if not host_ascii:
        return None

    port_part = ""
    if port.isdigit() and port.lstrip("0") != DEFAULT_PORTS.get(scheme, ""):
        port_part = ":" + str(int(port))

    return RealAddress(
        url=f"{scheme}://{host_ascii}{port_part}{after}",
        scheme=scheme,
        host=host_readable,
        host_ascii=host_ascii,
        notes=notes,
        user_part=user_part,
    )


def split_port(authority: str) -> tuple[str, str]:
    if authority.startswith("["):  # IPv6: [2001:db8::1]:8080
        close = authority.find("]")
        if close == -1:
            return authority, ""
        after = authority[close + 1:]
        return authority[: close + 1], after[1:] if after.startswith(":") else ""
    if ":" in authority:
        host, _, port = authority.rpartition(":")
        return host, port
    return authority, ""


def read_host(host: str, notes: set) -> tuple[str, str]:
    """Returns (host as the browser asks for it, readable host)."""
    if "%" in host:
        decoded = unquote(host)
        if decoded != host:
            notes.add("disguisedHost")
            host = decoded

    if host.startswith("[") and host.endswith("]"):
        try:
            ip = ipaddress.IPv6Address(host[1:-1].split("%")[0])
        except ValueError:
            return host.lower(), host.lower()
        notes.update({"ipAddress", "ipv6"})
        return f"[{ip.compressed}]", f"[{ip.compressed}]"

    mapped = map_like_browser(host)
    if mapped != host.lower():
        notes.add("disguisedHost")  # full-width letters, odd dots, …
    mapped = mapped.rstrip(".")
    if not mapped:
        return "", ""

    ipv4 = read_browser_ipv4(mapped)
    if ipv4:
        notes.add("ipAddress")
        if ipv4 != mapped:
            notes.add("ipTrick")
        return ipv4, ipv4

    if mapped.isascii():
        readable = to_readable(mapped)
        if readable != mapped:
            notes.add("otherAlphabet")  # written as xn--…, which is really another alphabet
        return mapped, readable

    notes.add("otherAlphabet")
    return to_ascii(mapped), mapped


def map_like_browser(host: str) -> str:
    """Lower-case, full-width → normal letters, 。．｡ → dots (the browser's "UTS-46" mapping)."""
    try:
        return idna.uts46_remap(host, std3_rules=False, transitional=False)
    except Exception:
        return host.lower()


def to_ascii(host: str) -> str:
    labels = []
    for label in host.split("."):
        if label.isascii():
            labels.append(label)
            continue
        try:
            labels.append(idna.alabel(label).decode("ascii"))
        except Exception:
            try:
                labels.append(label.encode("idna").decode("ascii"))
            except Exception:
                labels.append(label)
    return ".".join(labels)


def to_readable(host: str) -> str:
    labels = []
    for label in host.split("."):
        if label.startswith("xn--"):
            try:
                label = idna.ulabel(label)
            except Exception:
                pass
        labels.append(label)
    return ".".join(labels)


def read_other_scheme(scheme: str, text: str, notes: set) -> RealAddress:
    host = ""
    if scheme == "mailto":
        notes.add("email")
        address = unquote(text[len("mailto:"):].split("?")[0])
        if "@" in address:
            host = address.rsplit("@", 1)[1].strip().lower()
    elif scheme in ("tel", "sms", "callto"):
        notes.add("phone")
    elif scheme in ("javascript", "vbscript"):
        notes.add("javascript")
    elif scheme == "data":
        notes.add("dataLink")
    host_ascii = to_ascii(host) if host and not host.isascii() else host
    return RealAddress(url=scheme + text[len(scheme):], scheme=scheme, host=host, host_ascii=host_ascii, notes=notes)
