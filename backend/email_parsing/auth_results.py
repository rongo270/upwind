"""Finds the SPF, DKIM and DMARC results - did the sender prove who they are? - and whether
those results can be BELIEVED.

The receiving mail server (e.g. Gmail) writes them in the top "Authentication-Results" header:
    Authentication-Results: mx.google.com;
           dkim=pass header.i=@shop.example;
           spf=pass (google.com: domain of x@mailer.example …) smtp.mailfrom=x@mailer.example;
           dmarc=pass (p=NONE) header.from=shop.example
If there is no SPF result there, the "Received-SPF" header is used instead.

Can they be believed?  An attacker can write their own "dmarc=pass" line into the email.
Every server ADDS its lines on top, so we use only the TOP line - and its first word names
who wrote it (mx.google.com). That writer must be the server that RECEIVED the email: the
top "Received: … by mx.google.com …" line. The same owner (google.com) → confirmed.
  confirmed    the receiving server wrote it: every result is believed
  unconfirmed  we can't tell who wrote it: only FAILS are believed
               (a fake "pass" helps an attacker - a fake "fail" never does)
  none         the email has no results at all
Microsoft writes no name in its line; its servers are known (NAMELESS_WRITERS).
Known limit: a receiving server that adds NO results of its own, and doesn't remove fake ones
(the standard says it must), can still be fooled. Proving a DKIM signature ourselves needs the
internet (DNS) - that's for the remote service later.

  read_auth_results(all_headers) → {"spf": "pass", "dkim": None, "dmarc": "fail"}  (believed - for the badges)
  read_auth_details(all_headers) → AuthDetails: the same + the domains each check was about + the trust

Called by:  read_headers.py (read_auth_results), ../sender_risk/score_sender.py (read_auth_details)
Uses:       ../risk_common/owner_domain.py, limits.py
"""

import re
from dataclasses import dataclass

from email_parsing.limits import MAX_RECEIVED_TO_READ
from risk_common.owner_domain import owner_parts

COMMENT = re.compile(r"\([^()]*\)")                     # (google.com: domain of … designates …)
METHOD = re.compile(r"^\s*(spf|dkim|dmarc)\s*=\s*([a-z]+)", re.IGNORECASE)
PROPERTY = re.compile(r"\b(smtp\.mailfrom|header\.from|header\.d|header\.i)\s*=\s*\"?([^\s;\"]+)", re.IGNORECASE)
BY_SERVER = re.compile(r"\bby\s+([^\s;()\[\]]+)", re.IGNORECASE)
SPF_RECEIVER = re.compile(r"\breceiver=([^\s;]+)", re.IGNORECASE)
SPF_COMMENT_WRITER = re.compile(r"^\s*[a-z]+\s*\(\s*([^\s:()]+)\s*:", re.IGNORECASE)
SPF_WORDS = {"pass", "fail", "softfail", "neutral", "none", "temperror", "permerror"}
NAMELESS_WRITERS = {"outlook.com", "office365.com", "microsoft.com"}   # Microsoft names no writer


@dataclass
class AuthDetails:
    spf: str | None = None
    dkim: str | None = None
    dmarc: str | None = None
    spf_domain: str = ""          # the bounce address's domain that SPF checked   (smtp.mailfrom)
    dkim_domains: tuple = ()      # who signed - only the signatures that passed  (header.d / header.i)
    dmarc_domain: str = ""        # the From domain that DMARC checked             (header.from)
    writer: str = ""              # who wrote the results: "mx.google.com" ("" = not named)
    trust: str = "none"           # "confirmed" | "unconfirmed" | "none"
    ignored_passes: tuple = ()    # "pass" results not believed, because the writer is unconfirmed


def read_auth_results(all_headers: list[dict]) -> dict:
    details = read_auth_details(all_headers)
    return {"spf": details.spf, "dkim": details.dkim, "dmarc": details.dmarc}


def read_auth_details(all_headers: list[dict]) -> AuthDetails:
    details = AuthDetails()
    top_result = first_value(all_headers, "authentication-results")
    if top_result:
        read_top_result(top_result, details)
        details.trust = trust_of(details.writer, all_headers)

    if details.spf is None:
        received_spf = first_value(all_headers, "received-spf")
        words = received_spf.split() if received_spf else []
        if words and words[0].lower() in SPF_WORDS:
            details.spf = words[0].lower()
            if not top_result:
                details.trust = trust_of(spf_writer(received_spf), all_headers)

    if details.trust == "unconfirmed":
        forget_passes(details)
    return details


def read_top_result(value: str, details: AuthDetails):
    pieces = remove_comments(value).split(";")
    first = pieces[0].strip()
    if first and "=" not in first:          # "mx.google.com" - Microsoft starts straight with "spf=…"
        details.writer = first.split()[0].lower().rstrip(".")
        pieces = pieces[1:]

    dkim_results, signers = [], []
    for piece in pieces:
        method = METHOD.match(piece)
        if not method:
            continue
        name, outcome = method.group(1).lower(), method.group(2).lower()
        values = {key.lower(): value for key, value in PROPERTY.findall(piece)}
        if name == "spf" and details.spf is None:
            details.spf = outcome
            details.spf_domain = domain_of(values.get("smtp.mailfrom", ""))
        elif name == "dmarc" and details.dmarc is None:
            details.dmarc = outcome
            details.dmarc_domain = domain_of(values.get("header.from", ""))
        elif name == "dkim":
            dkim_results.append(outcome)    # an email can carry several signatures - one valid one is enough
            signer = domain_of(values.get("header.d") or values.get("header.i", ""))
            if outcome == "pass" and signer:
                signers.append(signer)
    if dkim_results:
        details.dkim = "pass" if "pass" in dkim_results else dkim_results[0]
        details.dkim_domains = tuple(dict.fromkeys(signers))


def trust_of(writer: str, all_headers: list[dict]) -> str:
    receiver = receiving_owner(all_headers)
    if receiver is None:
        return "unconfirmed"
    if not writer:
        return "confirmed" if receiver in NAMELESS_WRITERS else "unconfirmed"
    parts = owner_parts(writer)
    return "confirmed" if parts and parts.owner == receiver else "unconfirmed"


def receiving_owner(all_headers: list[dict]) -> str | None:
    """The owner of the server in the top "Received: … by <server>" line (IP addresses are skipped)."""
    received = [h["value"] for h in all_headers if h["name"].lower() == "received"]
    for value in received[:MAX_RECEIVED_TO_READ]:
        server = BY_SERVER.search(remove_comments(value))
        parts = owner_parts(server.group(1).lower().rstrip(".")) if server else None
        if parts:
            return parts.owner
    return None


def spf_writer(value: str) -> str:
    """Received-SPF: pass (google.com: domain of …) … receiver=mx.example.com; …"""
    found = SPF_RECEIVER.search(value) or SPF_COMMENT_WRITER.search(value)
    return found.group(1).lower().rstrip(".") if found else ""


def forget_passes(details: AuthDetails):
    ignored = []
    for name in ("spf", "dkim", "dmarc"):
        if getattr(details, name) == "pass":
            setattr(details, name, None)
            ignored.append(name)
    if "dkim" in ignored:
        details.dkim_domains = ()
    if "dmarc" in ignored:
        details.dmarc_domain = ""
    details.ignored_passes = tuple(ignored)


def remove_comments(text: str) -> str:
    for _ in range(5):                      # comments can sit inside comments
        text, count = COMMENT.subn(" ", text)
        if not count:
            break
    return text


def domain_of(value: str) -> str:
    """"bounce@mailer.example" / "@shop.example" / "shop.example" → "shop.example" """
    return value.rsplit("@", 1)[-1].strip().lower().rstrip(".")


def first_value(all_headers: list[dict], name: str) -> str | None:
    return next((h["value"] for h in all_headers if h["name"].lower() == name), None)
