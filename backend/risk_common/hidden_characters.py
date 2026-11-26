"""Invisible characters - the ones that can HIDE a word from filters ("Pay<zero-width space>Pal").

  INVISIBLE   every invisible character: removed before the wording check searches for phrases
  TRICKS      the ones used as tricks - NOT the innocent ones: zero-width joiners (emoji, Persian),
              the left/right marks and isolates that Hebrew and Arabic text use, the soft hyphen
              that newsletters use to break long words
  has_hidden_characters(text) → for a sender's name or a subject: a trick character, a soft hyphen,
              or a direction flip already shown as "[U+202E]" by ../email_parsing/decode_header_value.py

Called by:  ../sender_risk/check_display_name.py, ../sender_risk/check_fake_reply.py,
            ../content_risk/normalize_text.py
Uses:       nothing of ours
"""

import re

SOFT_HYPHEN = chr(0x00AD)
TRICKS = frozenset(chr(code) for code in (0x180E, 0x200B, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0xFEFF,
                                          0x202D, 0x202E))
INVISIBLE = TRICKS | frozenset(chr(code) for code in (0x00AD, 0x200C, 0x200D, 0x200E, 0x200F, 0x202A, 0x202B,
                                                      0x202C, 0x2066, 0x2067, 0x2068, 0x2069))
SHOWN_DIRECTION_FLIP = re.compile(r"\[U\+202[DE]\]")


def has_hidden_characters(text: str) -> bool:
    if not text:
        return False
    return any(ch in TRICKS or ch == SOFT_HYPHEN for ch in text) or SHOWN_DIRECTION_FLIP.search(text) is not None
