"""How many letters apart are two words?  Adding, removing, changing or SWAPPING one letter = 1.
(The "Damerau–Levenshtein" distance.)
  letters_apart("paypall", "paypal") → 1      (one letter added)
  letters_apart("paypla",  "paypal") → 1      (two letters swapped)
  letters_apart("paypaal1", "paypal") → 2
It stops early once the words are more than `most` apart — so it stays fast even for long names.

Called by:  brand_match.py, ../sender_risk/check_reply_paths.py
Uses:       nothing
"""


def letters_apart(first: str, second: str, most: int = 2) -> int:
    """Returns the distance, or most + 1 when it is bigger than `most`."""
    too_far = most + 1
    if abs(len(first) - len(second)) > most:
        return too_far

    two_rows_ago = None
    previous = list(range(len(second) + 1))
    for i in range(1, len(first) + 1):
        current = [i] + [0] * len(second)
        for j in range(1, len(second) + 1):
            change = 0 if first[i - 1] == second[j - 1] else 1
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + change)
            swapped = i > 1 and j > 1 and first[i - 1] == second[j - 2] and first[i - 2] == second[j - 1]
            if swapped:
                current[j] = min(current[j], two_rows_ago[j - 2] + 1)
        if min(current) > most:
            return too_far
        two_rows_ago, previous = previous, current
    return min(previous[-1], too_far)
