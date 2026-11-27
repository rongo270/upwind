"""The email's four PARTS, as the grade sees them - read from the checks' results.

  read_areas(result) → {"sender": Area, "wording": Area, "links": Area, "files": Area}
     level      "none" (nothing to check: no headers / no links / no files) · low · medium · high · veryHigh
     signs      the warning signs (medium and strong - weak notes never count), each with where it was:
                {"area": "links", "link": 2, "url": "https://…"} / {"area": "files", "file": "invoice.pdf"}
     smoking_gun  a sign real emails practically never have (grade_rules.SMOKING_GUNS for files,
                  a Very High link, or the sender on a list of known bad sites - grade_rules.ON_A_BAD_LIST)
     count / risky  how many links / files, and how many have warning signs
  Links and files: the part is as risky as its WORST link / file - never an average (one bad link
  among 200 newsletter links still counts fully).

Called by:  score_email.py
Uses:       grade_rules.py
"""

from dataclasses import dataclass, field

from verdict.grade_rules import LEVELS, ON_A_BAD_LIST, SMOKING_GUNS, at_least, share_of

WEB_SCHEMES = ("http", "https")


@dataclass
class Area:
    name: str
    level: str = "none"
    signs: list = field(default_factory=list)
    smoking_gun: bool = False
    count: int = 0
    risky: int = 0
    lowered: bool = False

    @property
    def share(self) -> float:
        strong = {sign["code"] for sign in self.signs if sign["strength"] == "strong"}
        return share_of(self.level, len(strong), self.smoking_gun)


def read_areas(result: dict) -> dict[str, Area]:
    return {
        "sender": check_area("sender", result.get("sender")),
        "wording": check_area("wording", result.get("wording")),
        "links": many_area("links", result.get("links") or []),
        "files": many_area("files", result.get("files") or []),
    }


def check_area(name: str, check: dict | None) -> Area:
    """The sender or the wording: one level + its reasons. No sender (pasted text) → "none"."""
    if not check:
        return Area(name)
    signs = [{**reason, "area": name} for reason in warning_signs(check)]
    return Area(name, level=check["level"], signs=signs, smoking_gun=any(s["code"] in ON_A_BAD_LIST for s in signs))


def many_area(name: str, items: list[dict]) -> Area:
    """The links or the files: the worst one decides."""
    area = Area(name, level="low" if items else "none", count=len(items))
    for number, item in enumerate(items, 1):
        risk = item.get("risk") or {"level": "low", "reasons": []}
        if LEVELS.index(risk["level"]) > LEVELS.index(area.level):
            area.level = risk["level"]
        if not at_least(risk["level"], "medium"):
            continue
        area.risky += 1
        where = {"link": number, "url": item.get("realUrl", "")} if name == "links" else {"file": item.get("name", "")}
        for reason in warning_signs(risk):
            area.signs.append({**reason, "area": name, **where})
            if name == "files" and reason["code"] in SMOKING_GUNS:
                area.smoking_gun = True
        if name == "links" and risk["level"] == "veryHigh":
            area.smoking_gun = True
    return area


def warning_signs(check: dict) -> list[dict]:
    return [reason for reason in check.get("reasons", []) if reason["strength"] != "weak"]
