"""All the safety limits for reading emails, in one place.

They keep one huge or deliberately broken email from slowing down or crashing the server.
"""

MAX_EMAIL_BYTES = 25 * 1024 * 1024   # bigger emails are refused (Gmail's limit is also 25 MB)
PARSE_TIMEOUT_SECONDS = 10           # splitting one email may take at most this long

MAX_PARTS = 500                      # stop after this many parts (body pieces + files)
MAX_DEPTH = 30                       # skip parts nested deeper than this (parts inside parts…)

MAX_HEADERS = 500                    # show at most this many header lines
MAX_HEADER_VALUE_CHARS = 50_000      # cut a single header value after this many characters

MAX_BODY_CHARS = 200 * 1024          # send at most this much body text to the page
MAX_HTML_CHARS = 5 * 1024 * 1024     # turn at most this much HTML into text
