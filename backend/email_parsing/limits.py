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

# Reader view - the email shown like a mail app shows it (backend/reader_view/)
MAX_READER_VIEW_CHARS = 5 * 1024 * 1024    # the safe copy of the email is cut after this much
MAX_INLINE_IMAGE_BYTES = 1024 * 1024       # pictures inside the email bigger than this are not shown
MAX_INLINE_IMAGES_BYTES = 5 * 1024 * 1024  # all pictures inside the email together

# Checking the sender (backend/sender_risk/ and auth_results.py)
MAX_RECEIVED_TO_READ = 50            # read at most this many "Received" lines to find the receiving server
MAX_SENDER_ADDRESSES = 10            # check at most this many addresses per From / Reply-To header
MAX_NAME_WORDS = 30                  # look at most at this many words of a sender's display name

# Checking the wording (backend/content_risk/)
MAX_WORDING_CHARS = 100_000          # check at most this much text per piece (subject / body / HTML version)
SHORT_NEW_TEXT_WORDS = 40            # a reply / forward whose OWN new text is shorter (and asks to act): its "> quoted" lines count fully
MAX_MATCHES_PER_KIND = 100           # stop counting one kind of phrase after this many in one piece
MAX_EXAMPLES = 3                     # show at most this many found phrases in one reason
MAX_EXAMPLE_CHARS = 80               # a found phrase longer than this is cut when shown
MAX_HIGHLIGHTS = 300                 # mark at most this many phrases in the Content tab

# Checking attachments (backend/file_risk/) - files are read in memory only, never saved, opened or run
MAX_ZIP_ENTRIES = 10_000             # a ZIP (or Word / Excel file) with more files inside is not opened
MAX_ZIP_DEPTH = 3                    # ZIPs inside ZIPs inside ZIPs…
MAX_INNER_FILE_BYTES = 5 * 1024 * 1024   # unpack at most this much of one file inside a ZIP / Office file
MAX_UNPACK_RATIO = 200               # an inner file that grows more than 200× when unpacked is a "zip bomb": skipped
MAX_OFFICE_PARTS_TO_READ = 200       # read at most this many inner parts of one Word / Excel / PowerPoint file
MAX_PDF_STREAMS = 2_000              # unpack at most this many compressed parts of one PDF
MAX_PDF_UNPACKED_BYTES = 20 * 1024 * 1024   # …and at most this much in total
MAX_LINKS_IN_FILE = 500              # take at most this many links from one PDF / Office file
MAX_PAGE_FILE_CHARS = 2 * 1024 * 1024    # read at most this much of an HTML / SVG attachment

# The domain lists - the refresh command ./dev/update-domain-lists.sh (backend/domain_lists/)
MAX_LIST_DOWNLOAD_BYTES = 100 * 1024 * 1024   # one downloaded list may be at most this big (today: 11 MB, 10 MB, ~1 MB)
MAX_LIST_UNPACKED_BYTES = 200 * 1024 * 1024   # … and the file inside Tranco's ZIP at most this big (today: 23 MB)
LIST_DOWNLOAD_TIMEOUT_SECONDS = 120           # give up on a download that takes longer than this

# The whole-email grade (backend/verdict/)
FEW_WORDS = 15                      # an email with pictures and fewer words than this is "mostly pictures"

# History - saved emails + the activity log (backend/database/, backend/email_history/, backend/activity_log/)
KEEP_DAYS = 60                       # saved emails AND activity rows are deleted after this many days
CLEANUP_EVERY_HOURS = 24             # how often the server looks for rows older than KEEP_DAYS
DATABASE_WAIT_SECONDS = 2            # wait at most this long for the database - then the scan goes on without saving
MAX_LISTED_EMAILS = 200              # the History window lists at most this many emails (newest first)
MAX_LISTED_ACTIONS = 200             # … and at most this many activity lines
MAX_SAVED_TEXT_CHARS = 300           # sender / subject / file name are cut to this for the list
MAX_SAVED_RESULT_BYTES = 10 * 1024 * 1024  # a bigger result keeps only its summary line - it can't be opened again
MAX_DATABASE_CONNECTIONS = 5         # each server keeps at most this many connections open (2 servers on AWS = 10)
DATABASE_RETRY_SECONDS = 15          # after the database failed, don't try again for this long (scans stay fast)
