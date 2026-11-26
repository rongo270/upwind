"""Collects the problems found while reading an email (not errors - the email is still shown).

Each problem has a code (the page turns it into a sentence in English or Hebrew)
and optional technical details. The same code is only reported once.

Codes: noHeaders, tooManyParts, tooDeep, tooManyHeaders, badCharset, brokenStructure, tooManyLinks
"""


class ParseWarnings:
    def __init__(self):
        self._details_by_code = {}

    def add(self, code: str, detail: str | None = None) -> None:
        details = self._details_by_code.setdefault(code, [])
        if detail and detail not in details and len(details) < 20:
            details.append(detail)

    def as_list(self) -> list[dict]:
        return [
            {"code": code, "detail": ", ".join(details) or None}
            for code, details in self._details_by_code.items()
        ]
