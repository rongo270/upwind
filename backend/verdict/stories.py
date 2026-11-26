"""The phishing STORY: which parts work TOGETHER. Phishing has three roles:
  disguise  a fake sender            (the sender part is Medium or more)
  lure      wording that pushes you  (the wording part is Medium or more)
  hook      something to click or open - a risky link, or a risky file
Each complete story adds a bonus to the grade (grade_rules.STORY_BONUS):
  linkPhishing   lure + a risky link
  malware        a risky file + (a lure or a disguise)
  scam           a disguise + a lure - no link or file needed (CEO fraud, gift cards, "pay this invoice")

  complete_stories(areas) → ["linkPhishing", "scam", …]

Called by:  score_email.py
Uses:       grade_rules.py
"""

from verdict.grade_rules import at_least


def complete_stories(areas: dict) -> list[str]:
    disguise = at_least(areas["sender"].level, "medium")
    lure = at_least(areas["wording"].level, "medium")
    link_hook = at_least(areas["links"].level, "medium")
    file_hook = at_least(areas["files"].level, "medium")
    stories = []
    if lure and link_hook:
        stories.append("linkPhishing")
    if file_hook and (lure or disguise):
        stories.append("malware")
    if disguise and lure:
        stories.append("scam")
    return stories
