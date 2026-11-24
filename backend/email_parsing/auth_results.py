"""Finds the SPF, DKIM and DMARC results — did the sender prove who they are?

They are written by the receiving mail server (e.g. Gmail) in the top
"Authentication-Results" header, like:  spf=pass ... dkim=pass ... dmarc=fail
If there is no SPF result there, the "Received-SPF" header is used instead.
A result is None when the email doesn't say.
"""

import re

RESULT_PATTERN = re.compile(r"\b(spf|dkim|dmarc)\s*=\s*([a-z]+)", re.IGNORECASE)
SPF_WORDS = {"pass", "fail", "softfail", "neutral", "none", "temperror", "permerror"}


def read_auth_results(all_headers: list[dict]) -> dict:
    results = {"spf": None, "dkim": None, "dmarc": None}

    # The first (top) one is the one added by the server that received the email.
    top_result = first_value(all_headers, "authentication-results")
    if top_result:
        found = {}
        for method, outcome in RESULT_PATTERN.findall(top_result):
            found.setdefault(method.lower(), []).append(outcome.lower())
        for method, outcomes in found.items():
            # An email can carry several DKIM signatures — one valid one is enough.
            results[method] = "pass" if "pass" in outcomes else outcomes[0]

    if results["spf"] is None:
        received_spf = first_value(all_headers, "received-spf")
        if received_spf:
            first_word = received_spf.split(maxsplit=1)[0].lower() if received_spf.split() else ""
            if first_word in SPF_WORDS:
                results["spf"] = first_word

    return results


def first_value(all_headers: list[dict], name: str) -> str | None:
    return next((h["value"] for h in all_headers if h["name"].lower() == name), None)
