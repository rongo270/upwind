"""Check: is the file really what its name says?  (its first bytes — file_type.py)

  strong  disguisedProgram   it is really a PROGRAM, but its name doesn't say so: "invoice.pdf" that starts with MZ
  medium  typeMismatch       it is another type than its name says: "photo.jpg" that is really a ZIP,
                             a ".doc" that is really RTF (a well-known way to deliver Word exploits)
Pictures are one family — a .png that is really a JPEG is harmless.
A program whose name SAYS it is one (setup.exe) is the name check's job (check_file_name.py).

Called by:  score_files.py
Uses:       file_type.py, ../risk_common/risk_levels.py
"""

from file_risk.file_type import expected_type, family, is_program, label
from risk_common.risk_levels import finding


def check_real_type(facts) -> list[dict]:
    real = facts.real_type
    if real is None:
        return []
    expected = expected_type(facts.name)
    if is_program(real):
        return [] if is_program(expected) else [finding("disguisedProgram", "strong", file=facts.name, realType=label(real))]
    if expected and family(expected) != family(real):
        return [finding("typeMismatch", "medium", file=facts.name, expected=label(expected), realType=label(real))]
    return []
