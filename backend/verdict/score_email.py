"""THE MAIN FILE of the whole-email grade: one score 0-100 and one level for the whole email.

    score_email(result) → {"score", "level", "areas", "stories", "topReasons", "moreReasons", "notChecked", "notes"}
       result = everything ../email_parsing/split_email.py found (sender, wording, links, files …)

  1. areas.py        the four parts - sender, wording, links, files - each with its level and warning signs
  2. trust.py        a confirmed, consistent, well-known sender lowers the WORDING one level (the only way down),
                     and what is normal from it - "call us" (grade_rules.NORMAL_FROM_TRUSTED) - stops counting
  3. grade_rules.py  each part takes its share of what is left up to 100 (missing parts take nothing)
  4. stories.py      parts that tell one phishing story together add a bonus
  5. grade_rules.py  the score → the level (Low / Medium / High / Very High)
  6. top_reasons.py  the strongest signs, ranked · coverage.py  what couldn't be checked, and notes
Promises (tested): a new warning sign never lowers the grade · a missing part never lowers it ·
the same sign twice counts once · always 0-100 · the same email always gets the same grade.

Called by:  ../email_parsing/split_email.py
Uses:       areas.py, trust.py, grade_rules.py, stories.py, top_reasons.py, coverage.py,
            ../risk_common/risk_levels.py (decide_level)
"""

from verdict.areas import read_areas
from verdict.coverage import not_checked, notes
from risk_common.risk_levels import decide_level
from verdict.grade_rules import NORMAL_FROM_TRUSTED, combined_score, level_of, one_level_lower, story_bonus
from verdict.stories import complete_stories
from verdict.top_reasons import top_reasons
from verdict.trust import is_trusted


def score_email(result: dict) -> dict:
    areas = read_areas(result)                                          # → areas.py
    trusted = is_trusted(result, areas)                                 # → trust.py
    if trusted and areas["wording"].level not in ("none", "low"):
        wording = areas["wording"]
        wording.signs = [sign for sign in wording.signs if sign["code"] not in NORMAL_FROM_TRUSTED]   # → grade_rules.py
        wording.level = one_level_lower(decide_level(wording.signs))
        wording.lowered = True

    stories = complete_stories(areas)                                   # → stories.py
    raw = combined_score([area.share for area in areas.values()])       # → grade_rules.py
    score = min(100, round(raw) + story_bonus(len(stories)))
    reasons, more = top_reasons(areas)                                  # → top_reasons.py
    return {
        "score": score,
        "level": level_of(score),                                       # → grade_rules.py
        "areas": {name: {"level": area.level, "count": area.count, "risky": area.risky, "lowered": area.lowered}
                  for name, area in areas.items()},
        "stories": stories,
        "topReasons": reasons,
        "moreReasons": more,
        "notChecked": not_checked(result, areas),                       # → coverage.py
        "notes": notes(result, areas, trusted),                         # → coverage.py
    }
