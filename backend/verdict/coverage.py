"""What the grade could NOT check - so a "Low" never looks more sure than it is.
("Low - but the sender couldn't be checked: no headers.")

  not_checked(result, areas) → [{"code": …, "values": {…}}]
     noSender             pasted text without headers: the sender couldn't be checked
     senderUnconfirmed    no SPF / DKIM / DMARC results, or ones we couldn't confirm
     filesNotFullyChecked locked / broken / too big / too many files inside: {files}
     tooManyLinks         more links than we check (MAX_LINKS)
     textCut              the message text was cut (too long)
     mostlyPictures       mostly pictures, almost no text - we can't read text in pictures yet (QR codes later)
     attachedEmail        an attached email: its links were checked, but it isn't graded as a whole email
     checkFailed          a check crashed (logged) - the result may miss something
     badListMissing       the list of known bad sites isn't installed (./dev/update-domain-lists.sh) -
                          only said when there are links or a sender to look up
     nothingToCheck       no text, no links, no files
  notes(result, areas, trusted) → information shown with the grade
     wordingLowered       the sender is confirmed and its links are its own → the wording counts one level lower
     insideAttachedEmail  some warning signs are inside an ATTACHED email (e.g. a phishing email forwarded to you)

Called by:  score_email.py
Uses:       grade_rules.py, ../email_parsing/limits.py, ../domain_lists/look_up_domain.py (list_date)
"""

import re

from domain_lists.look_up_domain import list_date
from email_parsing.limits import FEW_WORDS
from verdict.grade_rules import at_least

FILE_NOT_CHECKED = {"archiveNotOpened", "fileNotFullyChecked", "fileCantBeRead", "lockedArchive", "lockedDocument",
                    "pdfLocked", "tooManyFilesInArchive", "archiveTooDeep"}
SENDER_NOT_CONFIRMED = {"noAuthResults", "authUnconfirmed"}
MOST_NAMES = 3
WORD = re.compile(r"\w+")


def not_checked(result: dict, areas: dict) -> list[dict]:
    found = []
    sender = result.get("sender")
    if sender is None:
        found.append(item("noSender"))
    elif codes_in(sender) & SENDER_NOT_CONFIRMED:
        found.append(item("senderUnconfirmed"))
    unchecked = [f["name"] for f in result.get("files") or [] if codes_in(f.get("risk")) & FILE_NOT_CHECKED]
    if unchecked:
        found.append(item("filesNotFullyChecked", files=", ".join(unchecked[:MOST_NAMES])))
    if any(w["code"] == "tooManyLinks" for w in result.get("warnings") or []):
        found.append(item("tooManyLinks"))
    content = result.get("content") or {}
    if content.get("isCut"):
        found.append(item("textCut"))
    if is_mostly_pictures(result):
        found.append(item("mostlyPictures"))
    if any(f.get("isEmail") for f in result.get("files") or []):
        found.append(item("attachedEmail"))
    if any("checkCouldNotRun" in codes_in(check) for check in all_checks(result)):
        found.append(item("checkFailed"))
    if (sender is not None or areas["links"].level != "none") and list_date() is None:
        found.append(item("badListMissing"))
    if content.get("source", "none") == "none" and areas["links"].level == "none" and areas["files"].level == "none":
        found.append(item("nothingToCheck"))
    return found


def notes(result: dict, areas: dict, trusted: bool) -> list[dict]:
    found = [item("wordingLowered")] if trusted and areas["wording"].lowered else []
    attached = [f["name"] for f in result.get("files") or [] if f.get("isEmail")]
    risky_inside = [sign for sign in areas["links"].signs if sign["area"] == "links" and inside_attached(result, sign, attached)]
    if risky_inside:
        found.append(item("insideAttachedEmail"))
    return found


def is_mostly_pictures(result: dict) -> bool:
    html = (result.get("readerView") or {}).get("html", "")
    # Pictures a person SEES (../reader_view/safe_html.py): inside the email (<img) or blocked from the internet.
    # Invisible tracking pixels (md-tracking-pixel) don't count - a text email with a pixel isn't "pictures".
    has_pictures = "<img" in html or "md-blocked-image" in html
    words = len(WORD.findall((result.get("content") or {}).get("text", "")))
    return has_pictures and words < FEW_WORDS


def inside_attached(result: dict, sign: dict, attached_names: list[str]) -> bool:
    links = result.get("links") or []
    link = links[sign["link"] - 1] if 0 < sign.get("link", 0) <= len(links) else None
    places = link["foundIn"] if link else []
    return bool(places) and all(any((p.get("inFile") or "").startswith(name) for name in attached_names) for p in places)


def all_checks(result: dict) -> list:
    checks = [result.get("sender"), result.get("wording")]
    checks += [link.get("risk") for link in result.get("links") or []]
    checks += [f.get("risk") for f in result.get("files") or []]
    return [check for check in checks if check]


def codes_in(check: dict | None) -> set[str]:
    return {reason["code"] for reason in (check or {}).get("reasons", [])}


def item(code: str, **values) -> dict:
    return {"code": code, "values": {name: str(value) for name, value in values.items()}}
