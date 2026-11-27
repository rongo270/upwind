# Upwind home assignment - Mail Detector (phishing detector)

Ron's home assignment for the Upwind "Cloud Monitoring Engineer" job: an email phishing
detector with a simple web UI, later deployed on AWS with Terraform (2 EC2 behind an ALB,
RDS, CloudWatch). The full task is the PDF in this folder.

## Ron's #1 rule: structure

The program must be divided and structured as well as possible. Ron must always know
**where to look** for any feature and **where each function lives** - e.g. "email upload"
has one obvious place, and everything about it is there.

- **One feature = one folder.** Everything about that feature lives inside it - its JS and its CSS.
- **One job per file.** The file name says what it does (`file-picker.js`, not `utils.js`).
- **Clear function names** that say what they do (`getChosenFile`, not `handle`).
- **Import straight from the file that has the function** (ES modules / Python imports, no re-exports),
  so every import line tells you exactly where a function lives.
- **`frontend/main.js` and `backend/main.py` are the tables of contents**: they only switch the parts on.
- **Every file starts with a short comment** saying what it is for, **who calls it** ("Called by")
  and **which of our files it uses** ("Uses"). Main call sites get a short `# → file.py` arrow.
- **No "misc", "utils", "helpers" dumping grounds.**
- **All page text lives in `frontend/language/texts.js`**, always in both English and Hebrew.
  Never write page text straight into JS - use `setTranslatedText` so it follows the language switch.
  The backend sends codes (`errorTooBig`, `noHeaders`), never sentences.
- **Email data goes into the page as plain text only** (`textContent`), never as HTML.
  The ONE exception is the reader view: the server's safe copy (`backend/reader_view/`), shown only
  inside the locked frame (sandbox without scripts + a no-internet rule). Never loosen that frame.
- **Links that leave the page are defanged** (`hxxps://evil[.]com`) - Copy / Download (`tab-actions/defang.js`).
- **Every safety limit lives in `backend/email_parsing/limits.py`.**
- **Logs and the activity table never hold email content** - only codes, numbers and IDs
  (`activity_log/record_action.py`). The History reads and deletes only the visitor's OWN rows.
- **Keep the map below up to date** whenever a file is added, moved or removed.

## How we work

- Go slowly, one small step at a time. **Ask Ron questions before starting each step.**
- Explain in simple English. Ron wants to understand every piece.
- Never commit or push - Ron does that himself.
- Test emails must be fake (example domains) - the repo may become public. **Except `test-mails/`**: there Ron chose
  realistic made-up look-alike sites (paypal-notice.com, kvish6-tashlum.top), like real phishing.

## Where things are

```
job/
├── CLAUDE.md                       this file - rules + map
├── README.md                       the repo's FRONT PAGE, MINIMAL (Ron's choice): what it is, how to open HOW I BUILT IT,
│                                   run it (Mac / Docker - Windows too), the AWS picture (Mermaid) + one block of AWS
│                                   commands; everything else → WHAT_WE_BUILT.md
├── 00 - HOW I BUILT IT/            THE STORY for the reviewers - ONLY Ron's own Hebrew words from his notebook (typos
│   │                               fixed) - plain HTML, opens with a double-click, no internet
│   ├── OPEN ME.html                HOME: the title, Ron's intro, the numbers, AWS Structure, the Phishing Calculator
│   │                               (+ button → chapter 5), the brief (one card per chapter)
│   ├── chapters/                   one page per tab: 01-first-steps (sub-tabs 1.1 / 1.2), 02-file-upload,
│   │                               03-file-structure + 04-file-parts (sub-tabs Headers / content / files / links),
│   │                               05-file-score, 06-history, 07-terraform-and-aws (5 sub-tabs), 08-load-balancer,
│   │                               09-monitoring (3 sub-tabs), 10-extra (monitoring 2.0, expanding the links, Ron's 5 terms);
│   │                               each: brief → what I did → "how I thought" (ends with "מה בחרתי") → lessons
│   ├── look/                       journey.css (light + dark), theme-switch.js, tab-bar.js (THE LIST of the 10 tabs in 2 groups →
│   │                               big buttons; a dropdown on phones; back / next), sub-tabs.js, terms.js (Ron's 5 terms) + term-tips.js,
│   │                               screenshots.js (NN.png, number only), score-calculator.js (pick a level per part →
│   │                               the score, same rules as backend/verdict/grade_rules.py + stories.py)
│   └── screenshots/                01-26.png = [1]-[26] of Ron's draft (ABOUT.txt: what each shows); private details
│                                   (Gmail, the recruiter's name, AWS account number, home IP) covered with grey boxes
├── MY TODO - only for me.html      Ron's private to-do page (NOT in git): the 15-item plan Claude suggested on 27/11
├── WHAT_WE_BUILT.md                a detailed write-up of everything built so far (update it after each step)
├── Mail Detector.app               double-click → runs dev/open-app.sh
├── test-mails/                     50 REALISTIC emails for testing by hand: bad1-45 (phishing / scams) + good1-5 (normal);
│                                   11 in Hebrew, 10 with a small harmless fake file - written like real campaigns, NOT from
│                                   our code; ABOUT.md = one line per email (what it is). Never open their web addresses
├── .gitignore                      keeps secrets, .venv, logs, Terraform state (+ terraform/.build/) and the PDF
│                                   out of git (the list of known bad sites IS in git)
├── .gitattributes                  every text file keeps LF line endings, also when cloned on Windows (a CRLF clone
│                                   would silently break the bad-sites lookup and the .sh scripts)
├── Dockerfile                      THE BOX the AWS servers run: Python 3.12 + packages + backend/ + frontend/,
│                                   as user mailapp (no rights), AWS's database certificate inside; NO secrets;
│                                   believes X-Forwarded-For only from FORWARDED_ALLOW_IPS (our network on AWS)
├── .dockerignore                   an ALLOW-LIST: only backend/ + frontend/ go into the box (no tests, .venv, logs)
├── terraform/                      THE AWS SETUP AS CODE (Part 2) - run from here: init → plan → apply → destroy
│   ├── setup.tf                    the add-ons (AWS + archive), region eu-north-1, the Project tag on everything, ports
│   ├── network.tf                  VPC, 2 zones, public subnets (load balancer + NAT), private subnets (servers +
│   │                               database), internet gateway, ONE NAT, routes, the default guard emptied,
│   │                               a free private path to S3 (the box's pieces skip the NAT)
│   ├── security-groups.tf          THE GUARDS, all on one page: anyone →80→ load balancer →8000→ servers
│   │                               →5432→ database; servers →443 out. No SSH
│   ├── database.tf                 RDS PostgreSQL 16 (one zone, 1 day of backups, SSL required) + TWO users:
│   │                               the main one (password kept by AWS) only sets up; the app runs as
│   │                               mail_detector_app (only read / add / delete rows) - its password in Secrets Manager;
│   │                               its log → CloudWatch (slow queries > 1 s, never the values in them)
│   ├── container-registry.tf       THE SHELF (ECR) for the Docker box: scanned, names never reused, last 5 kept;
│   │                               the box's name = a fingerprint of its files → built + uploaded during apply
│   ├── push-image.sh               builds the box on the Mac and uploads it (run BY Terraform, only on new code)
│   ├── server-permissions.tf       THE SERVERS' BADGE (IAM role): our box, our 2 secrets, Session Manager, WRITE into
│   │                               our 2 log books, send numbers only as MailDetector - nothing else
│   ├── servers.tf                  the launch template (Amazon Linux ARM, t4g.micro "unlimited" = never slowed, the badge,
│   │                               hop limit 1, encrypted disk) + the Auto Scaling group: ALWAYS 2 (zone a + b), on the
│   │                               load balancer's list, judged by its health check, replaced one at a time on new code
│   ├── server-startup.sh           each server's FIRST-DAY CHECKLIST: Docker + the CloudWatch agent (CPU / memory / disk,
│   │                               this checklist's log) → the box → the 2 secrets → the setup (main user, once) → the
│   │                               app as the limited user (read-only, restarts by itself; its lines → CloudWatch);
│   │                               a failed step → one line "START-UP FAILED at step …" (→ the alarm startup-failed)
│   ├── load-balancer.tf            THE FRONT DOOR (ALB): port 80 in both public subnets → the list of servers (target
│   │                               group, port 8000), checked every 15 s on /api/health (2 fails → off the list)
│   ├── monitoring-logs.tf          THE DIARY (CloudWatch Logs, 7 days): /mail-detector/app (a stream per server),
│   │                               /mail-detector/startup, the database's log; 10 counters from the log books' lines;
│   │                               the BUSIEST BROWSERS (Contributor Insights: requests per browser, every minute);
│   │                               7 saved searches (Logs Insights → Saved queries → mail-detector)
│   ├── monitoring-database-events.tf  AWS'S NEWS ABOUT OUR DATABASE (EventBridge: created, backups, failures, low
│   │                               storage …) → the log book /aws/events/mail-detector-database
│   ├── monitoring-outside-check.tf THE OUTSIDE ROBOT (Synthetics canary): every 15 min opens the site over the internet;
│   │                               its private bucket for reports + its small badge; destroy leaves nothing behind
│   ├── outside-check.js            the robot's script: the page opens (says "Mail Detector") + /api/health says "ok"
│   ├── monitoring-alarms.tf        THE ALARM BELLS: 25 alarms, "balanced", no email - each says where to look first
│   │                               (healthy / CPU, memory, disk, cost / one browser flooding / failing / the database)
│   ├── monitoring-dashboard.tf     THE SCREEN: dashboard "mail-detector" - the alarms + one row per question of the PDF
│   │                               (healthy? / CPU, memory, disk / requests + busiest browsers / success or failure /
│   │                               where the logs are)
│   └── outputs.tf                  what apply prints at the end: the website + links to the dashboard, logs, alarms
├── dev/                            tools for running the project on Ron's Mac
│   ├── open-app.sh                 installs if needed, starts the database, (re)starts the backend, opens http://localhost:8000
│   ├── setup-backend.sh            creates backend/.venv and installs packages (only when needed)
│   ├── start-database.sh           starts PostgreSQL 16 (Homebrew) + creates mail_detector / mail_detector_test
│   │                               + sets both up (database/setup_database.py) - like an AWS server at start
│   ├── run-tests.sh                runs all backend tests
│   ├── check-email.sh              grades ONE email in the terminal → backend/check_email.py
│   ├── update-domain-lists.sh      THE REFRESH of the list of known bad sites (by hand, ~20 s) →
│   │                               backend/domain_lists/build_domain_list.py (no keys, no secrets)
│   ├── send-traffic.sh             sends real visits to OUR site on AWS (the 22 samples + 2 bad requests) so the
│   │                               dashboard moves; prints each answer code and which server gave it
│   │                               THE TEST TOOLS FOR AWS (README "Test it on AWS") - only ever OUR site:
│   ├── check-site.sh               after apply: ✓ / ✗ - both servers answer + healthy, a scan → High, saved + History,
│   │                               the logs from both servers, the alarms, the outside robot (localhost: AWS parts skipped)
│   ├── load-test.sh                how much can it take? 10 → 25 → 50 → 100 scans a second → load_test.py
│   ├── load_test.py                the load test's engine: scans ON TIME (a new visitor each), per step: answer time
│   │                               (normal / slowest 5%), failures, which server; stops at the limit; 70% = traffic-high
│   ├── break-it.sh                 breaks ONE thing on purpose + watches its alarm: stop-app (Session Manager: docker
│   │                               stop), flood, bad-requests, busy-cpu - each ends by itself
│   ├── check-destroyed.sh          after destroy: 29 direct questions to AWS + its tag search - nothing of ours left?
│   ├── our-aws-site.sh             (sourced) our site's address (terraform output; refuses any other), the region,
│   │                               "aws login first", the account number hidden
│   └── checklist-lines.sh          (sourced) the ✓ / ✗ / ! lines and the result at the end
├── backend/                        Python server (FastAPI) - serves the page AND the API
│   ├── main.py                     table of contents: creates the app, adds routes, serves frontend/
│   ├── check_email.py              THE COMMAND-LINE SCRIPT: an email file → the grade printed (--language he, --json);
│   │                               exit code = the level (0 Low · 1 Medium · 2 High · 3 Very High · 4 can't read)
│   ├── requirements.txt            packages the server needs (fastapi, uvicorn, urlextract, idna, publicsuffixlist,
│   │                               psycopg + psycopg-pool for PostgreSQL)
│   ├── requirements-dev.txt        packages only for tests (pytest, httpx)
│   ├── pytest.ini                  test settings
│   ├── server.log                  the running server's log (not in git)
│   ├── api/                        the web addresses (routes)
│   │   ├── parse_route.py          POST /api/parse - email in → the result out; saves it to History (savedId)
│   │   │                           + logs emailUploaded → scanFinished / scanFailed
│   │   ├── read_upload.py          reads the uploaded email, stops at 25 MB; its file name (X-File-Name header)
│   │   ├── history_route.py        GET/DELETE /api/history[/{id}] - this browser's saved emails (503 when no database)
│   │   ├── activity_route.py       GET /api/activity - this browser's activity; POST - the page reports exactLinkCopied
│   │   ├── health_route.py         GET /api/health - "ok" (for the launcher and the AWS load balancer; no database)
│   │   └── served_by_header.py     X-Served-By on every answer: which server answered (on AWS: the EC2's ID)
│   ├── email_parsing/              splitting an email into parts (uses Python's built-in "email" library)
│   │   ├── split_email.py          THE ENTRY: split_email(bytes) → headers, sender, content, wording, files, links,
│   │   │                           readerView, warnings
│   │   ├── limits.py               every safety limit (size, parts, depth, time…)
│   │   ├── read_headers.py         main headers + all headers
│   │   ├── decode_header_value.py  =?UTF-8?B?…?= / raw 8-bit / folded header → readable text
│   │   ├── auth_results.py         SPF / DKIM / DMARC results + can they be BELIEVED? (top line, written by the
│   │   │                           receiving server; unconfirmed → only fails are believed)
│   │   ├── message_parts.py        which parts are the MESSAGE, in order (prefer text or prefer HTML)
│   │   ├── read_body.py            the message text for the Content tab (text version wins)
│   │   ├── html_to_text.py         HTML → plain text, shows real link targets [in brackets]
│   │   ├── read_attachments.py     list of files: name, type, size, inline, attached email
│   │   ├── is_file_part.py         the rule: is this part a file or message text?
│   │   ├── safe_filename.py        decodes file names, removes paths, names nameless files
│   │   ├── walk_parts.py           safe walk over all parts (limits on count and depth)
│   │   ├── decode_text.py          bytes → text with charset fallbacks (part_text: the text of one part)
│   │   └── parse_warnings.py       collects reading problems as codes
│   ├── link_finding/               finding every link in an email (never opens or visits them)
│   │   ├── find_links.py           THE ENTRY: headers + every text/HTML part + attachments + attached emails
│   │   ├── find_links_in_text.py   links in plain text: scheme / www / IP / bare domains / defanged / split
│   │   ├── find_links_in_html.py   links in HTML: every address attribute, base, refresh, CSS, scripts, comments
│   │   ├── url_extract_finder.py   URLExtract (outside library) as a second opinion - with safety limits
│   │   ├── tld_list.py             the official list of web-address endings (com, il, рф …)
│   │   ├── real_address.py         where a link REALLY goes - read like a browser (WHATWG rules)
│   │   ├── browser_ipv4.py         IP tricks: 3232235777 / 0xC0A80101 / 0300.0250… → 192.168.1.1
│   │   ├── unwrap_redirects.py     Safe Links / Proofpoint / Google / ?url= / base64 → the hidden link
│   │   ├── data_links.py           data: links that hold a whole page
│   │   ├── tracking_pixel.py       the rule: is a picture an invisible tracking pixel? (1-3 px or hidden)
│   │   └── link_list.py            one list: merges duplicates, keeps every place found, adds hidden links
│   ├── risk_common/                SHARED by the link checks and the sender checks - the same rules for both
│   │   ├── risk_levels.py          THE RULES: on the bad list → Very High · strong → High · 2 medium → High ·
│   │   │                           1 medium → Medium · else Low
│   │   ├── brand_match.py          does a web address imitate a brand / your company? (look-alike, typo, wrong ending…)
│   │   ├── alphabets.py            mixed alphabets (pаypal), all-Cyrillic look-alikes (аррӏе.com), look_alike_mix for words
│   │   ├── owner_domain.py         who owns a web address (publicsuffixlist: shop.co.uk, user.github.io)
│   │   ├── look_alike_letters.py   "skeleton": а→a, 1→l, rn↔m (Unicode's confusables.txt); keep_case for names (PayPaI)
│   │   ├── letters_apart.py        how many letters apart (add / remove / change / swap = 1)
│   │   ├── recipient_company.py    the recipient's company from To/Cc (free mail skipped) - used as a brand
│   │   ├── hidden_characters.py    invisible characters: which are tricks, which are innocent (emoji, Hebrew marks)
│   │   ├── file_name_risk.py       the file-name rule (double extension, programs, disk images, archives) - links + files
│   │   ├── risk_lists.py           reads the lists in each folder's data/
│   │   └── data/                   EDITABLE LISTS: brands.json (73 - 25 Israeli, each tried on Tranco's 1M first;
│   │                               commonWords = whole word only), free_mail.txt,
│   │                               security_words.txt, file_endings.json, confusables.txt (Unicode 18)
│   ├── domain_lists/               THE LIST OF KNOWN BAD SITES - ONE plain text file (no database), looked up while
│   │   │                           scanning (no internet)
│   │   ├── build_domain_list.py    THE REFRESH (run by dev/update-domain-lists.sh): download → the safety filter
│   │   │                           (the good lists: a top site / a brand's own / a busy Umbrella hostname / a top
│   │   │                           site's www. - never "bad") → ONE line per name → the softer sites keep their
│   │   │                           rank → KEEP ONE (a name above covers the ones below) → data/bad-domains.txt
│   │   │                           (+ THE FILE'S FORMAT)
│   │   ├── download_sources.py     the 3 sources: Phishing.Database (THE bad list), Tranco (THE good list), Umbrella
│   │   │                           (only its good hostnames); Phishing.Database's MIT notice; not URLhaus / OpenPhish (why)
│   │   ├── read_sources.py         the untrusted downloads → clean names (bad lines skipped)
│   │   ├── look_up_domain.py       THE LOOKUP: the file read into memory once, as it is (+13 MB per app copy);
│   │   │                           the host + the names above it, up to its owner - a phone-book search (bisect)
│   │   │                           (DOMAIN_LIST_FILE = the tests' fake list)
│   │   ├── bad_list_findings.py    THE RULE: on the list → onBadList (Very High); the whole site fairly well known
│   │   │                           (the rank on its line) → onBadListKnownSite (High); the name defanged
│   │   └── data/                   bad-domains.txt (10.8 MB, IN git, sorted A to Z: "name", or "name 250000" for a
│   │                               softer site - made by the refresh only, goes into the box)
│   ├── link_risk/                  how risky is each link? local checks only - no internet
│   │   ├── score_links.py          THE ENTRY: runs every check → level + reasons; wrappers take hidden links' risk
│   │   ├── check_bad_list.py       on the list of known bad sites → ../domain_lists/bad_list_findings.py
│   │   ├── check_address_tricks.py IP / disguised IP / @ tricks / hidden characters / javascript: / data:
│   │   ├── check_file_link.py      a link to a dangerous file (path + ?parameters), clickable links only
│   │   ├── check_alphabets.py      mixed alphabets → ../risk_common/alphabets.py
│   │   ├── check_brand_lookalike.py  brand look-alikes → ../risk_common/brand_match.py, + the brand in the PATH
│   │   │                           (a KNOWN tracker's hidden link is cut out of its path first - judged by itself)
│   │   ├── check_risky_places.py   shorteners, free hosting, risky endings, login on http, ports, odd names
│   │   ├── check_text_mismatch.py  the link shows one site, goes to another OWNER
│   │   └── data/                   EDITABLE LISTS: shorteners.txt, free_hosting.txt,
│   │                               risky_endings.txt, click_tracking.txt, safe_link_services.txt (Proofpoint,
│   │                               Safe Links - kept apart: click_tracking.txt also softens "text shows another site")
│   ├── sender_risk/                is the sender who they say they are? local checks only - no internet
│   │   ├── score_sender.py         THE ENTRY: reads the facts once, runs every check → level + reasons
│   │   ├── sender_addresses.py     From / Reply-To / Sender / Return-Path read SAFELY (split raw, THEN decode)
│   │   ├── check_authentication.py SPF / DKIM / DMARC failed, missing, unconfirmed; mailing lists; DMARC for another domain
│   │   ├── check_display_name.py   the name vs. the address: "PayPal" <x@paypa1…>, company name from Gmail, your company
│   │   ├── check_sender_domain.py  the From domain: brand look-alikes, alphabets (same rules as links), free mail,
│   │   │                           on the list of known bad sites (../domain_lists/)
│   │   ├── check_reply_paths.py    Reply-To to free mail / a look-alike / another domain; bounces; "on behalf of"
│   │   ├── check_fake_reply.py     "RE:" with no earlier email; invisible characters in the subject
│   │   ├── sender_lists.py         the lists below + free mail / sending service / hidden-character questions
│   │   └── data/                   EDITABLE LISTS: sending_services.txt (Mailgun, SES, Comeet…), team_words.txt,
│   │                               company_words.txt ("PayPal Support" vs "Dana Mizrahi"), reply_prefixes.txt
│   ├── content_risk/               does the TEXT sound like phishing? (the "Wording" box) - English + Hebrew, no internet
│   │   ├── score_content.py        THE ENTRY: runs the checks → level + reasons + highlights (where to mark the words)
│   │   ├── content_text.py         which text: subject + the Content tab's text + the HTML version (main email only)
│   │   ├── normalize_text.py       one simple form first: lower-case, no invisible chars / niqqud, links blanked,
│   │   │                           "> quoted" lines skipped, "v e r i f y" joined - and where each letter came from
│   │   ├── phrase_patterns.py      the phrase format ( | or · ~ up to 3 words · * any ending · =no Hebrew prefix )
│   │   │                           → patterns; look-alike letters (acc0unt) and Hebrew prefixes (בחשבון) built in
│   │   ├── negation.py             "we will NEVER ask…" cancels a phrase - but "IF you do not verify…" doesn't
│   │   ├── check_phrases.py        the phrase kinds + KIND_STRENGTHS (login, private data, threat, money, boss,
│   │   │                           prize = High, reward, lottery, delivery, hurry, greeting, click) +
│   │   │                           COMBINATIONS: a reward + "click here" anywhere in the email → High
│   │   ├── check_text_tricks.py    words mixing alphabets (PаyPal), invisible characters inside words
│   │   └── data/                   EDITABLE LISTS: phrases_en.txt, phrases_he.txt (same sections in both)
│   ├── file_risk/                  is each ATTACHMENT dangerous? read in memory only - never saved, opened or run
│   │   ├── score_files.py          THE ENTRY: each file → level + reasons (a locked ZIP says only "locked" → Medium)
│   │   ├── inspect_file.py         reads a file ONCE (InspectedFiles) and sends it to the right reader below
│   │   ├── file_type.py            what it REALLY is from its first bytes ("magic bytes": %PDF, PK, MZ…PE, …)
│   │   ├── zip_reading.py          safe ZIP reading: count first, never unpack big / bomb parts
│   │   ├── archive_file.py         ZIP: names inside (programs, disk images), locked, nested up to 3 levels
│   │   ├── office_file.py          Word/Excel/PowerPoint: macros, remote template, DDE, programs inside, links
│   │   ├── old_office_file.py      .doc/.xls/.ppt light check: macro and password marks
│   │   ├── pdf_file.py             PDF (pdfid-style): /JavaScript, /Launch, files inside, forms, /URI links
│   │   ├── page_file.py            HTML/SVG: fake login page, code in a picture, "HTML smuggling"
│   │   ├── check_file_name.py      the NAME (double extension, program, direction flip, archive)
│   │   ├── check_real_type.py      the REAL type vs. the name (a program disguised as a PDF)
│   │   ├── check_inside.py         facts → reasons (macros, scripts, hidden programs, locked, not fully checked …)
│   │   └── data/                   file_signatures.json (magic bytes, endings → types, labels)
│   ├── reader_view/                the email shown like a mail app - a SAFE copy (nothing can run or load)
│   │   ├── make_reader_view.py     THE ENTRY: picks the parts a mail app shows, makes the safe copy
│   │   ├── safe_html.py            HTML rebuilt from an allow-list; links → data-link="N"; internet pictures blocked
│   │   ├── clean_css.py            CSS without url() / @import / expression (decodes \72-style tricks first)
│   │   ├── inline_images.py        pictures inside the email (cid:) → data: so they show with no internet
│   │   └── text_to_html.py         plain-text emails → escaped HTML with links marked
│   ├── verdict/                    ONE GRADE for the whole email: score 0-100 + Low / Medium / High / Very High
│   │   ├── score_email.py          THE ENTRY: the parts → trust → shares → stories → level, top signs, not checked
│   │   ├── grade_rules.py          EVERY NUMBER: shares (Medium 30% · High 60% · 2 strong 70% · smoking gun 90%),
│   │   │                           story bonus (+10, at most +20), bands (80 / 50 / 25), the smoking-gun list
│   │   ├── areas.py                the four parts (sender, wording, links, files) - links / files: the WORST one
│   │   ├── trust.py                the only way down: a confirmed, consistent sender lowers the WORDING one level
│   │   ├── stories.py              parts that work together: link phishing · malware · scam (no link / file needed)
│   │   ├── top_reasons.py          the strongest signs, ranked (smoking guns first, one of each part first)
│   │   └── coverage.py             what couldn't be checked (no headers, locked files, mostly pictures, no list of
│   │                               bad sites …) + notes
│   ├── cli/                        the command-line script's parts
│   │   ├── summary_text.py         the grade as plain text (the same words as the page)
│   │   ├── page_texts.py           reads frontend/language/texts.js, so the script and the page say the same
│   │   └── defang.py               links → hxxps://evil[.]com (the same rules as tab-actions/defang.js)
│   ├── database/                   PostgreSQL - on the Mac now, AWS RDS later (only DATABASE_URL changes)
│   │   ├── connect.py              THE ENTRY: database_connection() from a pool; DatabaseUnavailableError when down
│   │   │                           (then no retry for 15 s, so scans stay fast); DATABASE_URL picks the database;
│   │   │                           the app connects as its LIMITED user mail_detector_app - it never makes tables
│   │   ├── setup_database.py       THE SETUP, run BEFORE the app with the MAIN user: the tables + mail_detector_app
│   │   │                           + exactly SELECT / INSERT / DELETE on the 2 tables (a lock; safe to run again)
│   │   ├── tables.sql              THE TWO TABLES: saved_emails + activity_log (every column explained)
│   │   ├── create_tables.py        runs tables.sql (one step of setup_database.py)
│   │   ├── delete_old_rows.py      the 60-day cleanup: at start, then every 24 hours
│   │   └── safe_text.py            NUL / broken letters → "�" (PostgreSQL refuses them)
│   ├── visitor/
│   │   └── visitor_cookie.py       each browser's random ID cookie (HttpOnly, SameSite) - whose History is whose
│   ├── email_history/              the saved emails (table saved_emails) - always only the visitor's OWN
│   │   ├── save_email.py           a scan → one row: file name, sender, subject, level, score + the FULL result
│   │   ├── list_emails.py          the list lines, newest first
│   │   ├── get_email.py            one email with its result (someone else's → None, like a missing one)
│   │   └── delete_emails.py        delete one / all
│   ├── activity_log/               every action: a JSON log line (→ CloudWatch) + a row (table activity_log)
│   │   ├── action_codes.py         EVERY action code: visitor actions, the page's (exactLinkCopied), server events
│   │   ├── record_action.py        THE ENTRY: record_action (log + row) / log_server_event (log only);
│   │   │                           no email content; the visitor as an 8-letter fingerprint in the log
│   │   ├── list_actions.py         one visitor's activity, newest first (+ the email's name if still saved)
│   │   ├── json_log_format.py      every log line of ours as JSON (time, level, server, message + fields)
│   │   ├── log_every_request.py    ONE JSON line per request: method, path (no "?…"), status, ms, ip, the browser's
│   │   │                           fingerprint (→ the busiest-browsers count); successful health checks left out
│   │   └── server_name.py          which server (SERVER_NAME or the machine's name - which EC2 on AWS)
│   └── tests/
│       ├── sample_emails/          22 fake test emails, one per hard case (drag them into the page!)
│       │                           21-risky-attachments / 22-normal-attachments: the attachment check
│       ├── conftest.py             shared test helpers; sets up mail_detector_test, then the tests run as the
│       │                           LIMITED user; browser (a new cookie), empty_history, database_down, setup_connection;
│       │                           the TINY fake list of bad sites (FAKE_BAD_NAMES - example domains, never the real one)
│       ├── test_headers.py         test_content.py   test_files.py   test_links.py
│       ├── test_link_risk.py       every trick → High/Medium, and legitimate look-alikes must stay LOW;
│       │                           trackers hiding a real brand site → LOW, hiding a fake → still caught;
│       │                           Israeli look-alikes caught, the real Israeli sites + their neighbours LOW
│       ├── test_domain_lists.py    the list of known bad sites: ONE line per name, sorted, keep one, real sites
│       │                           never bad, the lookup stops at the owner, Very High / High / the sender,
│       │                           no list or a broken one → "not checked", the untrusted downloads, a failed
│       │                           download says why, the MIT notice, in git + in the box, the REAL file sorted
│       ├── test_sender_risk.py     sender tricks → High/Medium; sending services, people on Gmail, real replies → LOW;
│       │                           a fake "pass" is never believed
│       ├── test_wording.py         every phrase kind in English AND Hebrew, disguised words, "never" / "if",
│       │                           normal emails → LOW, marks on the right words, worst cases
│       ├── test_attachments.py     fake programs / macros / PDF scripts / booby-trapped ZIPs (all BUILT in the
│       │                           test - no real malware), normal files → LOW, zip + PDF bombs, broken files
│       ├── test_verdict.py         the whole-email grade: the design's example table, the promises on EVERY
│       │                           combination (a worse part never lowers it, missing = clean), stories, smoking
│       │                           guns, ranking, "not checked", the trust discount + every way to abuse it
│       ├── test_check_email.py     the command-line script: exit code = level, links defanged, Hebrew, JSON
│       ├── test_reader_view.py     41 known attack tricks - none may survive the safe copy
│       ├── test_hard_cases.py      worst cases: nesting, thousands of parts, garbage, damaged copies
│       ├── test_history.py         the cookie; saved, listed, opened as it was; another browser sees NOTHING;
│       │                           delete; 60-day cleanup; the database down → the scan still works
│       ├── test_database_setup.py  the setup runs again safely; the app user has EXACTLY read / add / delete -
│       │                           can't create / drop / empty / change tables, make users, read password hashes
│       ├── test_activity_log.py    every step recorded; the page may report only exactLinkCopied; JSON log lines
│       │                           with no email content; one line per request (its browser, no "?…", health
│       │                           checks left out); a faked X-Forwarded-For is NOT believed
│       └── test_api.py             the server: parse, too big, empty, garbage, health, page, X-Served-By
└── frontend/                       the web page (plain HTML/CSS/JS, no framework)
    ├── index.html                  page layout only
    ├── main.js                     table of contents: turns on each part of the page
    ├── base.css                    page-wide look (font, background, card) + the top buttons (History, New email)
    ├── tabs/                       reusable tabs (input tabs + result tabs)
    │   ├── tabs.js                 setupTabs / getActiveTab / openTab
    │   └── tabs.css
    ├── language/                   English / Hebrew
    │   ├── texts.js                EVERY text on the page, EN + HE
    │   ├── translate.js            puts the right-language text into the page (setTranslatedText)
    │   ├── language-switch.js      the EN | עב button + remembers the choice
    │   └── language-switch.css
    ├── email-input/                how the user gives us an email
    │   ├── file-picker.js          choose or drop a .txt/.eml file (getChosenFile)
    │   ├── paste-box.js            the paste text box (getPastedText)
    │   ├── read-email-file.js      reads the text inside a chosen file (for the Raw tab)
    │   ├── get-email-input.js      gives back the file + text, or the pasted text, or what's missing
    │   └── email-input.css
    ├── api/                        talking to the backend
    │   ├── parse-email.js          parseEmailOnServer: POST /api/parse (+ X-File-Name), turns failures into error keys
    │   ├── call-server.js          callServer: one request → { data } or { errorKey } (History + Activity)
    │   ├── history-api.js          fetchSavedEmails / fetchSavedEmail / deleteSavedEmail / deleteAllSavedEmails
    │   └── activity-api.js         fetchActivity / reportAction (fire and forget)
    ├── history/                    the History button + window ("My emails" tab), saved-email note
    │   ├── history-window.js       the button, the window (open / close / Escape), its two tabs
    │   ├── saved-emails-list.js    "My emails": badge, score, date, subject, sender, file - Open / Delete / Delete all
    │   ├── open-saved-email.js     a saved email → the normal result screen (Raw tab: "original not kept")
    │   ├── saved-note.js           "✓ Saved to your History" / "not saved" under the result line
    │   ├── format-date-time.js     26/11/2026, 10:42 (the same in both languages)
    │   └── history.css
    ├── activity/                   the activity log on the page
    │   ├── activity-list.js        the "Activity" tab: one sentence per action code, newest first
    │   └── report-risky-copy.js    "Copy exact" on a High-risk link → reportAction("exactLinkCopied")
    ├── scan/                       the Scan button - the real phishing check will start here
    │   ├── scan-button.js          on Scan: get the email → send to server → show result
    │   ├── scan-mode.js            input mode ↔ result mode; "Scan another email" (bottom) + "New email" (top,
    │   │                           next to History) start fresh
    │   └── scan-button.css         Scan + "Scan another email" buttons
    ├── tab-actions/                the Copy / Download buttons on every result tab (and on the grade card)
    │   ├── tab-actions.js          the buttons: copy to clipboard / save as a file
    │   ├── tab-text.js             each tab as plain text (links defanged; Raw = the original email)
    │   ├── verdict-text.js         the grade card as text - the same summary the terminal script prints
    │   ├── defang.js               https://evil.com → hxxps://evil[.]com
    │   ├── copy-to-clipboard.js    clipboard (with a fallback for plain http://)
    │   ├── download-file.js        saves text or the original file to Downloads
    │   ├── button-feedback.js      "Copied ✓" on a button for a moment (shared)
    │   └── tab-actions.css
    ├── reader-view/                "Show as the reader sees it" window
    │   ├── reader-view.js          the window: open / close, headers, markers switch, count line, attachments
    │   ├── reader-frame.js         the LOCKED frame (sandbox + no-internet rule) + hover / click / keyboard
    │   ├── link-markers.js         number tag after every link (same numbers as the Links tab)
    │   ├── picture-markers.js      🖼 in blocked pictures + visible "👁 tracking pixel" badges
    │   ├── link-hover-box.js       the box: where a link goes / a picture would load from (+ risk score later)
    │   └── reader-view.css
    └── result/                     everything under the Scan button
        ├── show-result.js          info line / error + the grade card + fills the five tabs; showSavedResult (History)
        ├── current-result.js       remembers the last scan (for Copy / Download, the reader view, the copy report)
        ├── verdict-card.js         THE GRADE CARD above the tabs: level + score + bar, why (the stories), notes,
        │                           the strongest signs, "not checked"
        ├── verdict-chips.js        the card's part chips [Sender High] … - click → that part's tab
        │                           (Links → the High / Medium filter)
        ├── verdict-display.js      shared by the card and its Copy text: which text key for each part of the grade
        ├── verdict-card.css        the card's look (colour follows the level; phone layout)
        ├── risk-display.js         shared by links AND the sender: risk badge + colours, reasons list,
        │                           link number, "found in" texts
        ├── link-copy-buttons.js    shared: "Copy safe" (defanged) / "Copy exact" for one link (→ activity/report-risky-copy.js)
        ├── warnings-list.js        yellow reading warnings
        ├── check-box.js            a check's box: level + reasons - Sender (Headers tab) and Wording (Content tab)
        ├── text-marks.js           marks the found words in a text (as plain text nodes - never HTML)
        ├── headers-tab.js          SPF / DKIM / DMARC badges, main headers, "show all headers"
        ├── content-tab.js          the message text with the phishing wording marked (+ notes: from HTML / none / cut)
        ├── links-tab.js            every link: risk + reasons, real site, as written, where found (never clickable)
        ├── links-filter.js         All · High · Medium · Low filter with counts (Copy / Download follow it);
        │                           setLinksFilter for the grade card's Links chip
        ├── files-tab.js            the list of files, each with its risk badge + reasons
        ├── raw-tab.js              the email exactly as it is (cut to 200 KB); from History: "original not kept"
        ├── format-size.js          bytes → "12 KB" / "25 MB" (formatSize)
        └── result.css
```

Planned, not built yet:
- **A remote service** - LIVE bad-link lists (the local list in `backend/domain_lists/` is BUILT - refreshed by
  hand), domain age, typosquatting against the top 1M domains; cached in ElastiCache. Never sends users' links out.
- Wording: text inside pictures (OCR, with QR codes later); languages other than English and Hebrew.
- Sender checks that need the internet (remote service): really proving DKIM signatures (DNS), domain age.
- `terraform/` (AWS) - steps 3-7 built and tested; step 7b (15 more alarms, the outside robot, the busiest
  browsers, AWS's database news) written, to be tested - together with the 4 test tools in dev/ (check-site,
  load-test, break-it, check-destroyed: written + checked on the Mac, not run on AWS yet). Then: the alarm
  traffic-high (all visitors together, at ~70% of the limit load-test.sh measures), then the demo plan.
  Maybe later: https through CloudFront (its own https address, no domain needed); email alerts (SNS).

## Reminders for Ron (say them at the right time)

- **Later step:** links hidden in QR-code images ("quishing") - needs an image-reading package.

## How to run

- **Open the app:** double-click **Mail Detector.app** (or `./dev/open-app.sh`). It opens http://localhost:8000.
  The server keeps running in the background; stop it with `pkill -f "uvicorn main:app"`.
- **API test page:** http://localhost:8000/docs
- **Run the tests:** `./dev/run-tests.sh` (add `-v` to see every test's name).
- **Grade one email in the terminal:** `./dev/check-email.sh path/to/email.eml` (`--language he`, `--json`).
- **Refresh the list of known bad sites:** `./dev/update-domain-lists.sh` (~25 s; commit the file, then restart the app, or
  `terraform apply` to put it into the box). Without the file the app works, and says "not checked".
- **Server errors:** `backend/server.log` (our lines are JSON - one per action). On AWS: CloudWatch →
  Log groups → `/mail-detector/app` (or `cd terraform && terraform output dashboard`).
- **Traffic for the AWS dashboard:** `./dev/send-traffic.sh "$(cd terraform && terraform output -raw website)"`.
- **Test the AWS site:** `./dev/check-site.sh` (after apply) · `./dev/load-test.sh` · `./dev/break-it.sh stop-app |
  flood | bad-requests | busy-cpu` · `./dev/check-destroyed.sh` (after destroy). They find the site by themselves.
- **The database:** PostgreSQL 16 runs in the background (`./dev/start-database.sh` starts it; stop it with
  `brew services stop postgresql@16`). Look inside: `psql -h localhost mail_detector`.
  The app connects as `mail_detector_app` (only read / add / delete rows); the setup (`start-database.sh`)
  makes the tables and that user.
- **The Docker box** (what AWS runs), from `job/`: `docker build -t mail-detector .` then
  `docker run --rm -p 8001:8000 -e DATABASE_URL=postgresql://mail_detector_app@host.docker.internal:5432/mail_detector mail-detector`
  → http://localhost:8001 (port 8001, so it doesn't clash with the normal app on 8000).
  The tests use their own database, `mail_detector_test`.
