"""The rules that turn findings into a risk level - all decisions in ONE place.

Every check returns "findings": what it found, how strong a sign it is, and its details:
  {"code": "brandLookAlike", "strength": "strong", "values": {"brand": "PayPal", "name": "paypa1"}}

Strength:
  strong - a clear phishing trick
  medium - a warning sign that can also be innocent
  weak   - shown as a note only; never raises the level

Level (decide_level):
  veryHigh - on a list of known bad sites (VERY_HIGH_CODES - ../domain_lists/bad_list_findings.py)
  high     - any strong finding, or 2+ different medium findings
  medium   - 1 medium finding
  low      - nothing else (weak notes may still be shown). "Low", never "safe": local checks can't
             prove a link is safe - only that they found no warning signs.

Called by:  ../link_risk/score_links.py and ../sender_risk/score_sender.py (decide_level, sort_findings, …),
            every check_*.py (finding)
Uses:       nothing of ours
"""

LEVELS = ["low", "medium", "high", "veryHigh"]   # from least to most risky
STRENGTHS = ["strong", "medium", "weak"]         # from strongest to weakest
VERY_HIGH_CODES = {"onBadList"}                  # on a list of known bad sites - Very High by itself
MAX_VALUE_CHARS = 200


def finding(code: str, strength: str, **values) -> dict:
    """One thing a check found. values = the details shown in the reason ({brand}, {file}, …)."""
    short = {name: cut(str(value)) for name, value in values.items()}
    return {"code": code, "strength": strength, "values": short}


def decide_level(findings: list[dict]) -> str:
    if any(f["code"] in VERY_HIGH_CODES for f in findings):
        return "veryHigh"
    if any(f["strength"] == "strong" for f in findings):
        return "high"
    medium_kinds = {f["code"] for f in findings if f["strength"] == "medium"}
    if len(medium_kinds) >= 2:
        return "high"
    if medium_kinds:
        return "medium"
    return "low"


def is_more_risky(level: str, than: str) -> bool:
    return LEVELS.index(level) > LEVELS.index(than)


def strength_of_level(level: str) -> str:
    """For "hides a risky link": a hidden HIGH link is a strong reason, a hidden MEDIUM one is medium."""
    return {"veryHigh": "strong", "high": "strong", "medium": "medium"}.get(level, "weak")


def sort_findings(findings: list[dict]) -> list[dict]:
    """Strongest first, the same finding only once."""
    unique, seen = [], set()
    for item in findings:
        key = (item["code"], tuple(sorted(item["values"].items())))
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return sorted(unique, key=lambda item: STRENGTHS.index(item["strength"]))


def cut(text: str) -> str:
    return text if len(text) <= MAX_VALUE_CHARS else text[:MAX_VALUE_CHARS] + "…"
