"""THE RULES of the whole-email grade - every number in ONE place.

The email has four parts ("areas"): the sender, the wording, the links, the files. Each already has its
own level (../risk_common/risk_levels.py). The grade COMBINES them into a score 0-100 and a level:

1. Each part takes a SHARE of what is left up to 100 (a missing part takes nothing - it never lowers the grade):
       Medium → 30%   High → 60%   High with 2+ different strong signs → 70%   a smoking gun → 90%
   One High part → 60. A Medium part on top takes 30% of the remaining 40 → 72.
2. Each complete phishing STORY adds 10 points (at most 20) - stories.py:
       link phishing = wording that pushes you + a risky link
       malware       = a risky file + (wording that pushes you, or a fake sender)
       scam          = a fake sender + wording that pushes you   (no link or file needed)
3. The level:  80-100 Very High · 50-79 High · 25-49 Medium · 0-24 Low ("no warning signs" - never "safe")
Smoking guns (Very High by themselves - Ron's choice): things real emails practically never carry -
the attachment signs below, and a link or sender ON A LIST OF KNOWN BAD SITES (ON_A_BAD_LIST).
The trusted-sender discount (Ron's choice) lowers only the wording, one level - trust.py.

Called by:  score_email.py, stories.py, areas.py, trust.py
Uses:       nothing of ours
"""

LEVELS = ["none", "low", "medium", "high", "veryHigh"]     # "none" = the part had nothing to check
SHARE = {"medium": 0.30, "high": 0.60, "veryHigh": 0.90}
SHARE_HIGH_WITH_TWO_STRONG = 0.70
SHARE_SMOKING_GUN = 0.90
STORY_BONUS = 10
MOST_STORY_BONUS = 20
BANDS = [(80, "veryHigh"), (50, "high"), (25, "medium"), (0, "low")]

# Attachment signs a real email practically never has → Very High by themselves.
SMOKING_GUNS = {"disguisedProgram", "doubleExtension", "nameHidesEnding", "programInside",
                "fakeLoginPage", "buildsFileInPage"}
# A link or the sender on a list of known bad sites (../domain_lists/) → Very High by itself.
# ("onBadListKnownSite" - a well-known site on the list, maybe hacked - is only a strong sign.)
ON_A_BAD_LIST = {"onBadList"}
# Wording that the trusted-sender discount never lowers.
NEVER_LOWERED = {"asksForPrivateData"}
# Wording that is NORMAL from a trusted sender, so the discount drops it altogether (28/11/2026): a real bank's
# fraud alert from its own confirmed domain says "if this wasn't you, call us at 03-…" - exactly what a
# "call us to cancel" scam says. (The price: a scammer's note sent through PayPal's own invoices - bad41 - too.)
NORMAL_FROM_TRUSTED = {"callbackScam"}
MOST_TOP_REASONS = 5


def at_least(level: str, than: str) -> bool:
    return LEVELS.index(level) >= LEVELS.index(than)


def share_of(level: str, strong_codes: int, smoking_gun: bool) -> float:
    if smoking_gun:
        return SHARE_SMOKING_GUN
    if level == "high" and strong_codes >= 2:
        return SHARE_HIGH_WITH_TWO_STRONG
    return SHARE.get(level, 0.0)


def combined_score(shares: list[float]) -> float:
    """100 × (1 − what every part leaves): each part takes its share of what is still left."""
    left = 1.0
    for share in shares:
        left *= 1.0 - share
    return 100.0 * (1.0 - left)


def story_bonus(story_count: int) -> int:
    return min(STORY_BONUS * story_count, MOST_STORY_BONUS)


def level_of(score: int) -> str:
    return next(level for floor, level in BANDS if score >= floor)


def one_level_lower(level: str) -> str:
    return {"veryHigh": "high", "high": "medium", "medium": "low"}.get(level, level)
