"""The summary the command-line script prints - the same grade the page shows, as plain text:

    Mail Detector - invoice.eml

    VERY HIGH RISK · 94/100 - Phishing - dangerous: don't click, don't reply, don't open its files
    Why: it pushes you to act and gives you a risky link; a fake sender with wording that pushes you

      Sender     High risk      The name says PayPal, but the address service@paypa1.example isn't PayPal's
      Wording    Medium risk    Asks you to log in or confirm your details: "verify your account"
      Links      High risk      1 of 3 links have warning signs
      Files      -              nothing to check

    The strongest signs:
      1. [Sender] The name says PayPal, but …
      2. [Links · link #2] looks like PayPal ("paypa1") but isn't PayPal's
    Not checked:
      - …
Every link in it is defanged (hxxps://evil[.]com) - it leaves the app.

  summary_text(result, file_name, language) → the text

Called by:  ../check_email.py
Uses:       page_texts.py (the page's own texts), defang.py
"""

from cli.defang import defang_text
from cli.page_texts import capital, page_texts, reason_text, translate

LEVEL_KEYS = {"low": "riskLow", "medium": "riskMedium", "high": "riskHigh", "veryHigh": "riskVeryHigh"}
AREA_KEYS = {"sender": "senderTitle", "wording": "wordingTitle", "links": "tabLinks", "files": "tabFiles"}
COUNT_KEYS = {"links": "verdictLinksCount", "files": "verdictFilesCount"}
LABEL_WIDTH = 11
LEVEL_WIDTH = 17    # "סיכון גבוה מאוד" is 15 letters - keep a gap after it


def summary_text(result: dict, file_name: str, language: str = "en") -> str:
    texts = page_texts(language)

    def say(key, **values):
        return translate(texts, key, values)

    verdict = result["verdict"]
    lines = [say("cliTitle", app=say("appName"), file=file_name), ""]
    lines.append(f"{say(LEVEL_KEYS[verdict['level']]).upper()} · {say('verdictScore', score=verdict['score'])}"
                 f" - {say('verdict' + capital(verdict['level']))}")
    if verdict["stories"]:
        lines.append(say("verdictWhy") + " " + "; ".join(say("story" + capital(story)) for story in verdict["stories"]))
    lines += [say("note" + capital(note["code"]), **note["values"]) for note in verdict["notes"]]

    lines.append("")
    for name, area in verdict["areas"].items():
        level = "-" if area["level"] == "none" else say(LEVEL_KEYS[area["level"]])
        label = say(AREA_KEYS[name])
        lines.append(f"  {label:<{LABEL_WIDTH}}{level:<{LEVEL_WIDTH}}{area_detail(name, area, verdict, texts, say)}")

    if verdict["topReasons"]:
        lines += ["", say("verdictTopReasons")]
        for number, sign in enumerate(verdict["topReasons"], 1):
            lines.append(f"  {number}. [{where(sign, say)}] {reason_text(texts, sign)}")
        if verdict["moreReasons"]:
            lines.append("  " + say("verdictMore", count=verdict["moreReasons"]))
    if verdict["notChecked"]:
        lines += ["", say("verdictNotChecked")]
        lines += [f"  - {say('notChecked' + capital(item['code']), **item['values'])}" for item in verdict["notChecked"]]
    lines += ["", say("cliOpenApp")]
    return defang_text("\n".join(lines))


def area_detail(name: str, area: dict, verdict: dict, texts: dict, say) -> str:
    if area["level"] == "none":
        return say("verdictAreaNone")
    if name in COUNT_KEYS:
        return say(COUNT_KEYS[name], risky=area["risky"], count=area["count"])
    first = next((sign for sign in verdict["topReasons"] if sign["area"] == name), None)
    return reason_text(texts, first) if first else say("verdictAreaClean")


def where(sign: dict, say) -> str:
    label = say(AREA_KEYS[sign["area"]])
    if sign.get("link"):
        return f"{label} · {say('verdictLinkNumber', number=sign['link'])}"
    if sign.get("file"):
        return f"{label} · {sign['file']}"
    return label
