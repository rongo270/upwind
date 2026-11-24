"""Reads an IPv4 address the way a browser does — including the disguised forms.

Browsers open ALL of these as 192.168.1.1, and attackers use them to hide an IP address:
  3232235777          one big number
  0xC0A80101          hexadecimal
  0300.0250.0001.01   octal (numbers that start with 0)
  192.168.257         the last number fills the remaining bytes
(These are the rules of the WHATWG URL standard that browsers follow.)

read_browser_ipv4("0xC0A80101") → "192.168.1.1";  not an IP → None

Called by:  real_address.py — read_host
Uses:       nothing of ours (Python's built-in ipaddress)
"""

import ipaddress


def read_browser_ipv4(host: str) -> str | None:
    parts = host.split(".")
    if len(parts) > 1 and parts[-1] == "":
        parts.pop()  # a dot at the very end is allowed
    if not parts or len(parts) > 4:
        return None
    if not looks_like_number(parts[-1]):
        return None  # browser rule: only a host that ENDS in a number is an IP address

    numbers = [read_number(part) for part in parts]
    if any(number is None for number in numbers):
        return None
    if any(number > 255 for number in numbers[:-1]):
        return None
    if numbers[-1] >= 256 ** (5 - len(numbers)):
        return None

    value = numbers[-1]
    for position, number in enumerate(numbers[:-1]):
        value += number * 256 ** (3 - position)
    return str(ipaddress.IPv4Address(value))


def looks_like_number(part: str) -> bool:
    if part[:2].lower() == "0x":
        return all(c in "0123456789abcdefABCDEF" for c in part[2:])
    return part.isascii() and part.isdigit()


def read_number(part: str) -> int | None:
    if part == "" or len(part) > 40:
        return None
    base = 10
    if part[:2].lower() == "0x":
        base, part = 16, part[2:]
    elif len(part) > 1 and part[0] == "0":
        base, part = 8, part[1:]
    if part == "":
        return 0
    if not part.isascii():
        return None
    try:
        return int(part, base)
    except ValueError:
        return None
