"""Reads the sender's addresses SAFELY: From, Reply-To, Sender, Return-Path.

The trap: a name like  =?UTF-8?B?U21pdGgsIEpvaG4=?=  decodes to  "Smith, John". Decode first and
the comma splits it into TWO addresses. So we split the RAW header into name + address first
(Python's built-in email.utils.getaddresses), and only THEN decode the name.

  read_sender_addresses(message) → SenderAddresses
      .from_list      [Address, …]   (normally exactly one)
      .from_headers   how many "From:" lines the email has (normally 1)
      .reply_to       [Address, …]
      .sender         Address | None
      .return_path    Address | None   (where bounces go)
  Address:  name "PayPal Support" · address "service@paypa1.com" · domain "paypa1.com"
            (as the internet asks for it: xn--… for other alphabets) · readable_domain (in its own
            alphabet) · parts (its owner - ../risk_common/owner_domain.py; None if unreadable)

Worst cases: broken headers, no "@", group syntax ("Team: a@x.com, b@y.com;"), giant names,
two From lines - never a crash. An address that can't be read has an empty domain.

Called by:  score_sender.py
Uses:       Python's built-in email.utils, ../email_parsing/decode_header_value.py,
            ../risk_common/owner_domain.py, ../link_finding/real_address.py (to_ascii, to_readable)
"""

import re
from dataclasses import dataclass, field
from email.utils import getaddresses

from email_parsing.decode_header_value import decode_header_value
from email_parsing.limits import MAX_HEADER_VALUE_CHARS, MAX_SENDER_ADDRESSES
from link_finding.real_address import to_ascii, to_readable
from risk_common.owner_domain import owner_parts

FOLDED_LINE = re.compile(r"\r?\n[ \t]*")


@dataclass(frozen=True)
class Address:
    name: str = ""
    address: str = ""
    domain: str = ""
    readable_domain: str = ""
    parts: object = None


@dataclass
class SenderAddresses:
    from_list: list = field(default_factory=list)
    from_headers: int = 0
    reply_to: list = field(default_factory=list)
    sender: Address | None = None
    return_path: Address | None = None


def read_sender_addresses(message) -> SenderAddresses:
    raw_from = raw_values(message, "From")
    senders = addresses_in(raw_values(message, "Sender"))
    bounces = addresses_in(raw_values(message, "Return-Path"))
    return SenderAddresses(
        from_list=addresses_in(raw_from),
        from_headers=len(raw_from),
        reply_to=addresses_in(raw_values(message, "Reply-To")),
        sender=senders[0] if senders else None,
        return_path=bounces[0] if bounces else None,
    )


def raw_values(message, name: str) -> list[str]:
    values = message.get_all(name) or []
    return [FOLDED_LINE.sub(" ", str(value))[:MAX_HEADER_VALUE_CHARS] for value in values[:MAX_SENDER_ADDRESSES]]


def addresses_in(values: list[str]) -> list[Address]:
    found = []
    for value in values:
        try:
            pairs = getaddresses([value])          # → name and address, still RAW
        except Exception:
            pairs = []
        readable = [(name, address) for name, address in pairs if name or address]
        if not readable and value.strip() and value.strip() != "<>":
            found.append(Address(address=decode_header_value(value)))   # can't be read: no domain
        for name, address in readable:
            found.append(make_address(name, address))
    return found[:MAX_SENDER_ADDRESSES]


def make_address(raw_name: str, raw_address: str) -> Address:
    name = decode_header_value(raw_name) if raw_name else ""          # only NOW decode the name
    address = decode_header_value(raw_address) if raw_address else ""
    if "@" not in address:
        return Address(name=name, address=address)
    domain = address.rsplit("@", 1)[1].strip().lower().rstrip(".")
    try:
        ascii_domain = to_ascii(domain)
        parts = owner_parts(ascii_domain)
    except Exception:
        ascii_domain, parts = domain, None
    return Address(
        name=name,
        address=address,
        domain=ascii_domain,
        readable_domain=to_readable(ascii_domain),
        parts=parts,
    )
