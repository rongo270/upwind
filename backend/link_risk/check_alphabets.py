"""Check: letters from DIFFERENT alphabets in a link's web address — a classic look-alike trick.

  pаypal.com   Latin + Cyrillic "а" in one name                        → mixedAlphabets (strong)
  аррӏе.com    all Cyrillic, but looks exactly like "apple", English ending → wholeNameLookAlike (strong)
  пример.рф, דוגמה.ישראל   one other alphabet — real sites                → otherAlphabet (weak)
The rules themselves are shared with the sender checks: ../risk_common/alphabets.py.

Called by:  score_links.py
Uses:       ../risk_common/alphabets.py, ../risk_common/owner_domain.py
"""

from risk_common.alphabets import host_alphabet_findings
from risk_common.owner_domain import owner_parts


def check_alphabets(link: dict, context) -> list[dict]:
    parts = owner_parts(link.get("hostAscii"))
    if not parts:
        return []
    return host_alphabet_findings(link.get("host") or "", parts)  # → ../risk_common/alphabets.py
