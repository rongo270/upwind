"""Every action the activity log knows — one place to see them all.

VISITOR_ACTIONS  something a person did: written to the server log AND to the activity_log table
                 (their Activity list in the History window shows them)
PAGE_ACTIONS     the few the PAGE reports by itself (POST /api/activity) — the server can't see them happen.
                 Only these codes are accepted from the page, so nobody can write junk into the log.
SERVER_EVENTS    the server's own events: server log only (they don't belong to any person)

Called by:  activity_log/record_action.py (checks every code), api/activity_route.py (PAGE_ACTIONS)
"""

VISITOR_ACTIONS = {
    "emailUploaded",      # an email arrived — size, file or pasted
    "scanFinished",       # the grade is ready — level, score, how long it took
    "scanFailed",         # it couldn't be read — the error code (too big / empty / can't read / too complex)
    "savedEmailOpened",   # an old email was opened from History
    "savedEmailDeleted",  # one saved email was deleted
    "historyCleared",     # "Delete all" — how many
    "exactLinkCopied",    # a High-risk link was copied WITHOUT the safe [.] form — a real warning sign
}

PAGE_ACTIONS = {"exactLinkCopied"}

SERVER_EVENTS = {
    "serverStarted",        # which server (on AWS: which EC2) started
    "oldEmailsCleaned",     # the 60-day cleanup — how many emails and activity rows it removed
    "databaseUnavailable",  # the database couldn't be reached — the scan went on without saving
}
