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

# Finding links (backend/link_finding/)
MAX_LINKS = 1000                     # stop after this many different links
MAX_LINK_CHARS = 2000                # longer links are cut when shown (they are still checked in full)
MAX_TEXT_FOR_LINKS = 5 * 1024 * 1024 # search at most this much of one text / HTML part
MAX_URLEXTRACT_CHARS = 1024 * 1024   # give URLExtract at most this much text per email (it is slow on junk)
MAX_UNWRAP_DEPTH = 5                 # links hidden inside links inside links…
MAX_HTML_DEPTH = 3                   # HTML inside HTML (comments, srcdoc frames, data: links)
MAX_ATTACHED_EMAIL_DEPTH = 3         # emails attached inside attached emails…
MAX_DATA_LINK_BYTES = 1024 * 1024    # read at most this much of a data: link

# Reader view — the email shown like a mail app shows it (backend/reader_view/)
MAX_READER_VIEW_CHARS = 5 * 1024 * 1024    # the safe copy of the email is cut after this much
MAX_INLINE_IMAGE_BYTES = 1024 * 1024       # pictures inside the email bigger than this are not shown
MAX_INLINE_IMAGES_BYTES = 5 * 1024 * 1024  # all pictures inside the email together

# Checking the sender (backend/sender_risk/ and auth_results.py)
MAX_RECEIVED_TO_READ = 50            # read at most this many "Received" lines to find the receiving server
MAX_SENDER_ADDRESSES = 10            # check at most this many addresses per From / Reply-To header
MAX_NAME_WORDS = 30                  # look at most at this many words of a sender's display name

# Checking the wording (backend/content_risk/)
MAX_WORDING_CHARS = 100_000          # check at most this much text per piece (subject / body / HTML version)
MAX_MATCHES_PER_KIND = 100           # stop counting one kind of phrase after this many in one piece
MAX_EXAMPLES = 3                     # show at most this many found phrases in one reason
MAX_EXAMPLE_CHARS = 80               # a found phrase longer than this is cut when shown
MAX_HIGHLIGHTS = 300                 # mark at most this many phrases in the Content tab
