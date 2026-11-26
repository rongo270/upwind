-- The two tables of Mail Detector's History — the same on Ron's Mac and on AWS RDS.
-- Run by database/create_tables.py the first time the server reaches the database.
-- "IF NOT EXISTS" makes it safe to run again and again (and by both AWS servers at once).

-- saved_emails: ONE ROW PER SCANNED EMAIL — what the History window lists and opens again.
CREATE TABLE IF NOT EXISTS saved_emails (
    id          uuid        PRIMARY KEY,                 -- random, so nobody can guess another person's email
    visitor_id  uuid        NOT NULL,                    -- whose email it is (the browser's cookie — visitor/)
    scanned_at  timestamptz NOT NULL DEFAULT now(),      -- when it was scanned; deleted after KEEP_DAYS (60)
    file_name   text,                                    -- invoice.eml — empty when the email was pasted
    sender      text        NOT NULL DEFAULT '',         -- the From line, for the list
    subject     text        NOT NULL DEFAULT '',         -- the subject, for the list
    level       text        NOT NULL CHECK (level IN ('low', 'medium', 'high', 'veryHigh')),
    score       smallint    NOT NULL CHECK (score BETWEEN 0 AND 100),
    result      jsonb                                    -- the full result (every tab); empty when too big to keep
);

-- activity_log: ONE ROW PER ACTION — uploaded, scanned, failed, opened, deleted, copied a risky link.
-- Never any email text, links or addresses here: only codes, numbers and IDs.
CREATE TABLE IF NOT EXISTS activity_log (
    id          bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- the row's number, in order
    happened_at timestamptz NOT NULL DEFAULT now(),      -- when; deleted after KEEP_DAYS (60)
    visitor_id  uuid        NOT NULL,                    -- who did it
    action      text        NOT NULL,                    -- a code from activity_log/action_codes.py
    email_id    uuid        REFERENCES saved_emails (id) ON DELETE SET NULL,  -- which email; emptied if it is deleted
    details     jsonb       NOT NULL DEFAULT '{}',       -- the extra facts: size, level, score, how long, error code
    server_name text        NOT NULL DEFAULT ''          -- which server did it (on AWS: which of the two EC2s)
);

-- Fast lookups: "this person's rows, newest first", "rows older than 60 days", "rows about this email".
CREATE INDEX IF NOT EXISTS saved_emails_by_visitor ON saved_emails (visitor_id, scanned_at DESC);
CREATE INDEX IF NOT EXISTS saved_emails_by_age     ON saved_emails (scanned_at);
CREATE INDEX IF NOT EXISTS activity_log_by_visitor ON activity_log (visitor_id, happened_at DESC);
CREATE INDEX IF NOT EXISTS activity_log_by_age     ON activity_log (happened_at);
CREATE INDEX IF NOT EXISTS activity_log_by_email   ON activity_log (email_id);
