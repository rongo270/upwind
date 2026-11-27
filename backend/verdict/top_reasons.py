"""The strongest warning signs of the whole email, RANKED - what the grade shows first.

Order:  1. smoking guns (an EXE disguised as a PDF, a site on a list of known bad sites …)
        2. strong signs   3. medium signs
        inside each group: the part that adds the most to the grade first, then the order they were found
Then the STORY first: the strongest sign of EACH part comes before any second sign of a part - so the
top 5 shows the fake sender AND the risky link AND the wording, not five signs about the sender.
The same sign twice counts once (the same reason on the same link / file / part).
Weak notes are never in the list - they are in each tab.

  top_reasons(areas) → (the first MOST_TOP_REASONS signs, how many more there are)
     each sign: {"area", "code", "strength", "values", ("about"), ("link", "url") | ("file")}

Called by:  score_email.py
Uses:       grade_rules.py
"""

from verdict.grade_rules import MOST_TOP_REASONS, ON_A_BAD_LIST, SMOKING_GUNS

STRENGTH_ORDER = {"strong": 1, "medium": 2}


def is_smoking_gun(area_name: str, code: str) -> bool:
    return (area_name == "files" and code in SMOKING_GUNS) or code in ON_A_BAD_LIST


def top_reasons(areas: dict) -> tuple[list[dict], int]:
    ranked, seen = [], set()
    for area in areas.values():
        for order, sign in enumerate(area.signs):
            key = (area.name, sign["code"], tuple(sorted(sign["values"].items())), sign.get("link"), sign.get("file"))
            if key in seen:
                continue
            seen.add(key)
            group = 0 if is_smoking_gun(area.name, sign["code"]) else STRENGTH_ORDER.get(sign["strength"], 3)
            ranked.append(((group, -area.share, order), sign))
    ranked.sort(key=lambda pair: pair[0])
    signs = [sign for _key, sign in ranked]
    first_of_each = [sign for number, sign in enumerate(signs)
                     if all(other["area"] != sign["area"] for other in signs[:number])]
    signs = first_of_each + [sign for sign in signs if sign not in first_of_each]
    return signs[:MOST_TOP_REASONS], max(0, len(signs) - MOST_TOP_REASONS)
