"""THE COMMAND-LINE SCRIPT — the assignment's "accepts a text file and prints a summary".

    python check_email.py invoice.eml                  → the summary, in English
    python check_email.py invoice.eml --language he    → in Hebrew
    python check_email.py invoice.eml --json           → the grade and every risk as JSON (for other programs)
    Easiest, from the project folder:   ./dev/check-email.sh path/to/email.eml

The exit code IS the level, so other scripts can act on it:
    0 Low · 1 Medium · 2 High · 3 Very High · 4 the file couldn't be read
It runs the SAME checks as the web page (email_parsing/split_email.py) — locally; nothing is sent anywhere.
Every link it prints is defanged (hxxps://evil[.]com).

Called by:  Ron / any other script, from the terminal (dev/check-email.sh)
Uses:       email_parsing/split_email.py, cli/summary_text.py, cli/page_texts.py, cli/defang.py, email_parsing/limits.py
"""

import argparse
import json
import sys
from pathlib import Path

from cli.defang import defang_text
from cli.page_texts import page_texts, translate
from cli.summary_text import summary_text
from email_parsing.limits import MAX_EMAIL_BYTES
from email_parsing.split_email import EmailTooComplexError, split_email

EXIT_CODES = {"low": 0, "medium": 1, "high": 2, "veryHigh": 3}
COULD_NOT_READ = 4


def main(arguments: list[str] | None = None) -> int:
    options = read_options(arguments)
    texts = page_texts(options.language)
    path = Path(options.file)

    problem = file_problem(path)
    if problem:
        print(translate(texts, *problem), file=sys.stderr)
        return COULD_NOT_READ
    try:
        result = split_email(path.read_bytes())                    # → email_parsing/split_email.py
    except EmailTooComplexError:
        print(translate(texts, "errorTooComplex"), file=sys.stderr)
        return COULD_NOT_READ
    except Exception:
        print(translate(texts, "errorCannotParse"), file=sys.stderr)
        return COULD_NOT_READ

    if options.json:
        print(defang_text(json.dumps(json_summary(result, path.name), ensure_ascii=False, indent=2)))
    else:
        print(summary_text(result, path.name, options.language))  # → cli/summary_text.py
    return EXIT_CODES[result["verdict"]["level"]]


def read_options(arguments):
    parser = argparse.ArgumentParser(prog="check_email.py", description="Mail Detector: grade one email file.")
    parser.add_argument("file", help="the email: a .eml or .txt file")
    parser.add_argument("--language", choices=["en", "he"], default="en", help="the summary's language")
    parser.add_argument("--json", action="store_true", help="print JSON instead of the summary")
    return parser.parse_args(arguments)


def file_problem(path: Path) -> tuple | None:
    if not path.is_file():
        return "cliFileNotFound", {"file": str(path)}
    size = path.stat().st_size
    if size == 0:
        return "errorEmptyFile", {}
    if size > MAX_EMAIL_BYTES:
        return "errorTooBig", {"limit": f"{MAX_EMAIL_BYTES // (1024 * 1024)} MB"}
    return None


def json_summary(result: dict, file_name: str) -> dict:
    return {
        "file": file_name,
        "verdict": result["verdict"],
        "sender": result["sender"],
        "wording": {"level": result["wording"]["level"], "reasons": result["wording"]["reasons"]},
        "links": [{"number": n, "url": link["realUrl"], "risk": link["risk"]} for n, link in enumerate(result["links"], 1)],
        "files": [{"name": file["name"], "risk": file["risk"]} for file in result["files"]],
    }


if __name__ == "__main__":
    sys.exit(main())
