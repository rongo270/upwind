# Mail Detector - what we built

*A detailed write-up of the work so far (up to 26 Nov 2026).*

**In short:** Mail Detector is a web app that takes an email (a `.eml` / `.txt` file or pasted text) and
tells you how likely it is to be phishing - and **why**. It splits the email into its parts, finds every
link (even hidden ones), shows the email safely "as the reader sees it", and runs four checks - **links,
the sender, the wording, the attachments** - each giving **Low / Medium / High** with plain-language
reasons, in **English and Hebrew**. The four are then combined into **one grade for the whole email** -
a score 0-100 and **Low / Medium / High / Very High** - which a command-line script also prints.
Every scan is **saved to a History** (a PostgreSQL database - AWS RDS later), and every action goes into an
**activity log** (JSON log lines for CloudWatch + a table the page shows).
The checks run locally: no link is ever opened and nothing is sent to the internet - also the **list of
~385,000 known bad sites**, one plain text file refreshed by hand (5.12).
748 backend tests and 230 browser checks pass.

---

## Contents

1. [The assignment and where we are](#1-the-assignment-and-where-we-are)
2. [How to run it and test it](#2-how-to-run-it-and-test-it)
3. [How the project is organized](#3-how-the-project-is-organized)
4. [What happens when you press Scan](#4-what-happens-when-you-press-scan)
5. [The parts, one by one](#5-the-parts-one-by-one)
   - 5.1 The page · 5.2 Splitting the email · 5.3 Finding links · 5.4 The reader view
   - 5.5 Link risk · 5.6 The sender check · 5.7 The wording check · 5.8 The attachment check
   - 5.9 The whole-email grade · 5.10 The command-line script · 5.11 History + the activity log
   - 5.12 The list of known bad sites
6. [The grading rules (the same everywhere)](#6-the-grading-rules-the-same-everywhere)
7. [Safety rules we keep](#7-safety-rules-we-keep)
8. [Outside packages - and why](#8-outside-packages--and-why)
9. [Tests](#9-tests)
10. [Decisions Ron made](#10-decisions-ron-made)
11. [Known limits (honest list)](#11-known-limits-honest-list)
12. [What is left](#12-what-is-left)

---

## 1. The assignment and where we are

The Upwind "Cloud Monitoring Engineer" home assignment (the PDF in this folder) has two parts:
**Part 1** - an email phishing detector with a simple UI; **Part 2** - deploy it on AWS with Terraform
(2 EC2 behind a load balancer, RDS, CloudWatch monitoring).

| Requirement | Status |
|---|---|
| Upload an email (.eml / .txt / paste) + a simple UI | ✅ done |
| Suspicious links | ✅ done - very thorough (5.3, 5.5) |
| Spoofed sender | ✅ done (5.6) |
| Suspicious wording | ✅ done, English + Hebrew (5.7) |
| Attachment analysis | ✅ done, incl. links inside PDF / Office files (5.8) |
| Risk scoring | ✅ per link, sender, wording and file + ✅ one grade for the whole email, on the page and in the script (5.9) |
| A script that reads a file and prints a summary | ✅ done (5.10) |
| History of actions | ✅ saved emails + an activity log, in PostgreSQL (→ RDS on AWS) (5.11) |
| AWS: Terraform, 2 EC2, ALB, RDS, CloudWatch | ✅ built and tested on AWS (steps 3-7: network, guards, database, 2 servers in Docker, the load balancer, CloudWatch monitoring), destroyed + checked after each test; README written; step 7b (15 more alarms, the outside robot, the busiest browsers, AWS's database news) written, to be tested; next: a load test, then the demo plan |
| Bonus: ElastiCache, Gmail add-on | ⏳ |

---

## 2. How to run it and test it

| What | How |
|---|---|
| Open the app | double-click **Mail Detector.app** (it runs `dev/open-app.sh`) → http://localhost:8000 |
| What the launcher does | installs packages only when `requirements.txt` changed (`dev/setup-backend.sh`), makes sure PostgreSQL runs (`dev/start-database.sh`), stops any old server, starts a new one, waits for `/api/health`, opens the browser |
| The database | PostgreSQL 16 (Homebrew), started by `dev/start-database.sh`; databases `mail_detector` (real) and `mail_detector_test` (tests only). Stop it: `brew services stop postgresql@16`. Look inside: `psql -h localhost mail_detector` |
| Stop the server | `pkill -f "uvicorn main:app"` |
| API test page | http://localhost:8000/docs |
| Backend tests | `./dev/run-tests.sh` (add `-v` for every test's name) |
| Grade one email in the terminal | `./dev/check-email.sh path/to/email.eml` (`--language he`, `--json`) |
| Server errors | `backend/server.log` |
| The Docker box (what AWS runs) | from `job/`: `docker build -t mail-detector .` → `docker run --rm -p 8001:8000 -e DATABASE_URL=postgresql://mail_detector_app@host.docker.internal:5432/mail_detector mail-detector` → http://localhost:8001 |
| AWS (Terraform) | from `terraform/`: `terraform init` (once) → `plan` (shows only) → `apply` (builds) → `destroy` (deletes all). Sign in first with `aws login` |
| After `apply` | `./dev/check-site.sh` - a ✓ / ✗ checklist: both servers answer and are healthy, a scan works and is saved, the logs arrive from both servers, the alarms, the dashboard (also `http://localhost:8000` - the AWS parts skipped) |
| How much can it take? | `./dev/load-test.sh` - 10 → 25 → 50 → 100 scans a second, 1 minute each; stops at the limit |
| Break it on purpose | `./dev/break-it.sh stop-app` / `flood` / `bad-requests` / `busy-cpu` - says which alarm should ring and when, then watches it |
| After `destroy` | `./dev/check-destroyed.sh` - asks AWS, kind by kind, that nothing of ours is left |
| The traffic you choose | `./dev/custom-traffic.sh --pages 100 --scans 50 --missing 20 --empty 10 --minutes 5` - page visits, scans, missing pages (404), empty emails (422), spread over N minutes; `--emails test-mails` for the realistic ones (also `http://localhost:8000`) |
| The test panel | double-click **Test Panel.app** → http://localhost:8002 - the 5 test tools above (+ `send-traffic.sh` and `custom-traffic.sh`) as buttons, with the output live; stop it: `pkill -f panel_server.py` |
| Try it | drag any file from `backend/tests/sample_emails/` into the page (22 fake test emails) |

**The API:**
- `POST /api/parse` - the raw email in → everything out (JSON). Refuses more than **25 MB**, gives up after
  **10 seconds**. Errors are codes the page translates: `errorTooBig` (413), `errorEmptyFile`,
  `errorTooComplex`, `errorCannotParse` (422).
  It also saves the scan to the History and answers `savedId` (null = the database is down: not saved).
- `GET /api/history` · `GET /api/history/{id}` · `DELETE /api/history/{id}` · `DELETE /api/history` -
  this browser's saved emails (5.11). Database down → 503 `historyUnavailable`.
- `GET /api/activity` · `POST /api/activity` - this browser's activity log; the page may report only
  `exactLinkCopied` (5.11).
- `GET /api/health` - "ok" (for the launcher, and the AWS load balancer's health check). It never touches the database.
- Every answer carries `X-Served-By: <server name>` - on AWS, which of the 2 servers answered (`api/served_by_header.py`).

---

## 3. How the project is organized

**Ron's #1 rule - structure:** you must always know *where to look*.
- **One feature = one folder**, **one job per file**, clear names (`file-picker.js`, never `utils.js`).
- **Import straight from the file that has the function** - every import line says where a function lives.
- **Every file starts with a comment:** what it does, **"Called by"** and **"Uses"**; main call sites have a `# → file.py` arrow.
- `frontend/main.js` and `backend/main.py` are **tables of contents** - they only switch the parts on.
- **All page text** is in `frontend/language/texts.js`, always in English **and** Hebrew (309 texts each).
  The backend sends **codes** (`brandLookAlike`), never sentences. The command-line script reads the same file.
- **Every safety limit** is in `backend/email_parsing/limits.py` (46 limits).

**The folders:**

| Folder | What it does |
|---|---|
| `frontend/` | the page - plain HTML / CSS / JavaScript, no framework, no build step |
| `backend/api/` | the web addresses (`/api/parse`, `/api/history`, `/api/activity`, `/api/health`) |
| `backend/email_parsing/` | splits an email into headers, message text and files |
| `backend/link_finding/` | finds every link, wherever it hides |
| `backend/reader_view/` | the safe copy of the email, shown like a mail app |
| `backend/risk_common/` | the rules SHARED by all checks (grading, brands, owners, look-alike letters …) |
| `backend/link_risk/` | how risky each link is |
| `backend/domain_lists/` | the list of known bad sites (one plain text file): the refresh (download, filter with the well-known sites, keep one) and the lookup |
| `backend/sender_risk/` | is the sender who they say they are? |
| `backend/content_risk/` | does the text sound like phishing? |
| `backend/file_risk/` | is each attachment dangerous? |
| `backend/verdict/` | ONE grade for the whole email (score 0-100 + level) |
| `backend/cli/` + `backend/check_email.py` | the command-line script that prints the grade |
| `backend/database/` | the PostgreSQL connection, the two tables, the 60-day cleanup |
| `backend/visitor/` | the browser's random ID cookie - whose History is whose |
| `backend/email_history/` | save / list / open / delete saved emails |
| `backend/activity_log/` | record every action: a JSON log line + a table row |
| `backend/tests/` | 748 tests + 22 sample emails |
| `dev/` | the launcher, the database starter, the test script, `check-email.sh` and `update-domain-lists.sh` for Ron's Mac |
| `terraform/` | the AWS setup as code: network, guards, the database, the Docker shelf, the servers, the load balancer, monitoring (logs, alarms, a dashboard) |

---

## 4. What happens when you press Scan

```
the page (frontend/scan/scan-button.js)
   │  POST /api/parse  (the raw email)
   ▼
backend/api/parse_route.py      - 25 MB limit, 10 s timeout, error codes
   ▼
backend/email_parsing/split_email.py   THE ENTRY - in this order:
   1. read the email (Python's built-in "email" library)      pasted text with no headers → a shorter path
   2. read_headers.py            → headers (main + all) + SPF / DKIM / DMARC
   3. sender_risk/score_sender.py      → sender: level + reasons
   4. link_finding/find_links.py        → every link (also inside PDF / Office files)
   5. link_risk/score_links.py          → each link's level + reasons
   6. read_body.py                      → content (the message text)
   7. content_risk/score_content.py     → wording: level + reasons + where to mark the words
   8. read_attachments.py + file_risk/score_files.py → files, each with level + reasons
   9. reader_view/make_reader_view.py   → the safe copy of the email
  10. verdict/score_email.py            → ONE grade for the whole email (last - it reads all the above)
   ▼
   ▼
back in parse_route.py: email_history/save_email.py saves it (→ savedId); activity_log/record_action.py
   writes emailUploaded → scanFinished (or scanFailed) to the log AND the activity_log table
   ▼
JSON: {headers, sender, content, wording, files, links, readerView, warnings, verdict, savedId}
   ▼
the page fills the tabs: Headers (+ Sender box) · Content (+ Wording box, marks) · Links (+ filter) · Files · Raw
   + "✓ Saved to your History" under the result line
```
Each attachment is read **once** (`file_risk/inspect_file.py` remembers it) - link finding needs its links,
the attachment check needs its risks.

---

## 5. The parts, one by one

### 5.1 The page

- **Giving an email:** choose or drop a `.eml` / `.txt` file, or paste the text. After a scan the inputs hide;
  **"Scan another email"** (bottom) or the small **"New email"** (top, next to History) starts fresh.
- **English / עברית** switch (the top corner opposite History - both flip sides in Hebrew); Hebrew turns the
  whole page right-to-left. English names inside
  Hebrew text stay readable (`<bdi>` and invisible "isolate" marks).
- **Result tabs:** Headers · Content · Links (with count) · Files (with count) · Raw.
- **Copy / Download** on every tab. Links that leave the page are **"defanged"** - `hxxps://evil[.]com` -
  so they can't be clicked where they are pasted. The Raw tab copies the original email exactly.
- **Email data always goes into the page as plain text** (`textContent`), never as HTML - an email can't
  run code in our page. The only exception is the reader view's locked frame (5.4).

### 5.2 Splitting the email (`backend/email_parsing/`)

- Uses Python's built-in `email` library in its forgiving mode (**compat32**), changed so header bytes that
  aren't English are kept (`KeepRawHeaders`) and decoded properly - Hebrew names and subjects work.
- **Headers:** decodes `=?UTF-8?B?…?=`, raw 8-bit bytes and folded lines; unknown character sets still read;
  invisible direction-flip characters are shown as visible markers (`[U+202E]`).
- **Message text:** when an email has a text AND an HTML version, the Content tab shows the text version;
  HTML-only emails are turned into text, with each link's real target in `[brackets]`.
- **Files:** names decoded and made safe (`../../x` → `x`), size, type, inline pictures, attached emails.
- **Problems that don't stop the reading become warnings** (codes): too many parts, too deep, broken base64,
  bad character set, missing dividers …
- **Worst cases:** thousands of parts, parts nested 3,000 deep, giant header values, random garbage bytes,
  damaged copies of every sample - never a crash, never slow (see the limits in `limits.py`).

### 5.3 Finding links (`backend/link_finding/`)

A link can hide in many places; we look in all of them - and **never visit or open any link**.

| Where | How |
|---|---|
| Headers | `List-Unsubscribe` & co, and any header with `://` |
| Plain text | our own finders: `https://…`, `www.…`, IP addresses, bare domains (`paypal-secure.com/login`), "defanged" links (`hxxp`, `[.]`), links broken over lines |
| HTML | every address attribute (`href`, `src`, `action`, `background` …), `<base>`, meta refresh, CSS `url()`, scripts, comments, `srcdoc` frames - up to 3 levels of HTML inside HTML |
| Attachments | HTML / SVG pages, text files (`.txt .ics .url` …), attached emails (as full emails, 3 levels deep), and **inside PDF / Word / Excel / PowerPoint** (5.8) |
| `data:` links | a whole page hidden inside a link is opened (in memory) and searched too |

- **A second opinion:** the URLExtract package also searches the text (with a time/size budget, because it
  is slow on junk). It uses the official list of web-address endings (`com`, `il`, `рф` …).
- **Where a link REALLY goes** - read the way a **browser** reads it (the WHATWG URL rules), not the way it
  looks: `http://google.com@evil.com` → evil.com · `http://3232235777/` → 192.168.1.1 · `%65vil.com` →
  evil.com · full-width letters · other alphabets → the `xn--` form the browser really asks for.
- **Wrapped links are unwrapped:** Microsoft Safe Links, Proofpoint (v2/v3), Google redirects, `?url=`,
  base64 in the address, addresses in the path - up to 5 levels. The hidden link becomes its own link.
- **Tracking pixels** (1-3 px, size 0, or hidden with CSS) are recognized - they tell the sender you opened
  the email.
- **One list:** the same link found in many places is ONE link, keeping every place it was found
  ("Found in: HTML link · invoice.pdf") and the text shown on it.

### 5.4 The reader view (`backend/reader_view/` + `frontend/reader-view/`)

"👁 Show as the reader sees it" shows the email like a mail app - **safely**:
- **The server makes a safe copy:** the HTML is rebuilt from an **allow-list** of harmless tags and
  attributes; scripts, frames, forms' targets, event handlers (`onerror=`) are removed; CSS is cleaned
  (escapes and comments decoded first, then `url()`, `@import`, `expression()` removed).
  **41 known attack tricks** are tested - none survives.
- **Pictures from the internet are blocked** (they could track you) - shown as 🖼 with where they would load
  from. Pictures inside the email itself are shown (as `data:`). Tracking pixels get a visible **👁 badge**.
- **The page shows it in a LOCKED frame:** `sandbox` without scripts + a rule that nothing may load from the
  internet. (Tested with the browser's network log: no request leaves.)
- **Every link gets a small number tag** (the same number as in the Links tab), coloured by its risk.
  Hover / tap shows a box: where it really goes, its risk and reasons. Clicking **pins** the box with
  **"Copy safe"** (defanged) / **"Copy exact"** buttons - a link is never opened.

### 5.5 Link risk (`backend/link_risk/` + `backend/risk_common/`)

Each link gets **Low / Medium / High** and the reasons. **Strong** signs (High by themselves):

| Kind | Examples |
|---|---|
| Brand look-alikes | `paypa1.com`, `pаypal.com` (Russian а), `rnicrosoft.com`, `pay-pal.com`, `paypal.co` (wrong ending), `paypall.com` (1 letter off), `paypal-verify.com` (brand + security word) |
| Your own company's look-alike | `upw1nd.io` for an email sent to someone at `upwind.io` |
| Alphabet tricks | mixed alphabets in one name; an all-Cyrillic name that looks exactly like `apple` |
| Address tricks | disguised IPs (`0xC0A80101`), `paypal.com@evil.com`, hidden characters, `%65vil`, `javascript:`, `data:` pages |
| Dangerous files | `invoice.pdf.exe`, `setup.exe` (also hidden in `?file=` and encoded twice) |
| The text shows another site | the link text says `mybank.com`, the link goes to another **owner** |
| A wrapper hiding a risky link | Safe Links around `paypa1.com` → as risky as what it hides, and names it ("hides link #3") |
| **On the list of known bad sites** | **Very High** by itself (5.12) - or High when the whole site is a fairly well-known one (maybe hacked) |

**Medium** signs: the brand mentioned in the name / path (`paypal-fees-guide.com`, `evil.com/paypal/`),
shorteners (`bit.ly`), free hosting (`*.github.io`), a login page over plain `http`, unusual ports, IP
addresses, archives and disk images, `@` in a link. **Weak notes** (never raise the level): no `http://`,
defanged, tracking pixel, `mailto:`, click-tracking services, plain http, risky endings, very long names.

**Trackers hiding a real brand site** (found by Ron in a real job-digest email):
`awstrack.me/L0/https://chromewebstore.google.com/…` (Amazon SES) used to be "Google named on a site that
isn't Google's" (Medium), and so the whole email was "Suspicious". Now, on a **known** tracker or safe-link
service (`click_tracking.txt` + `safe_link_services.txt`: SES, SendGrid, Mailchimp, Proofpoint …), the hidden
link is cut out of the path before looking for a brand. It is judged by itself and passes its risk up, so a
tracker hiding a fake site is still High. Any **other** site keeps the whole path:
`evil-shop.example/https://www.paypal.com/signin` shows evil-shop's own page, so it stays Medium.

How it works, in short:
- **Who OWNS an address:** the Public Suffix List (`login.paypal.com` → paypal.com; `shop.co.uk` → shop.co.uk;
  `evil.github.io` → evil.github.io). Owners are compared, never full names.
- **Look-alike letters:** Unicode's official look-alike table (`confusables.txt`, v18) + hacker digits
  (3→e 4→a 5→s 7→t) give each name a "skeleton"; `paypa1` and `paypal` have the same skeleton.
- **Letters apart:** adding / removing / changing / swapping one letter = 1 (Damerau-Levenshtein).
- **73 brands** in `brands.json`, each with the domains it really owns (+ country endings). Short brands
  (`ups`, `apple`) count only as a whole word, so `groups.google.com` and `pineapple.com` are fine; brand
  words that are also normal words or surnames (`ledger`, `outlook`, `mizrahi`) too (`commonWords`).
- **25 of them Israeli, added 27 Nov** (Discount, FIBI, Yahav, Massad, Mercantile, One Zero, Max, Cal, Amex,
  PayBox, Bituach Leumi, the Tax Authority, the Police, Bezeq, Meuhedet, El Al, Shufersal, Rami Levy, the
  Electric Company, Israel Railways, Kvish 6, 10bis, Migdal, Egged …). Each was **tried on all 1 million Tranco
  sites first**: obvious picks were left out or narrowed because they would flag real sites - "Clalit" flags
  `clalbit.co.il` (a real insurer), "Leumit" flags `leumi.co.il` (Bank Leumi!), "HOT" 70 sites incl.
  `t-mobile.com`, "Cellcom" `cellcom.com`, "Max" `max.com`, "Cal" 202 sites. Left: 4 small sites with one
  medium sign.
- **The Links tab:** each link with its number, risk badge, reasons, real site, how it was written, where it
  was found - **never clickable**. A **filter** All · High · Medium · Low (with counts); Copy follows it.

### 5.6 The sender check (`backend/sender_risk/`)

The **Sender** box at the top of the Headers tab. Is the sender who they say they are?

| | Strong | Medium | Weak (note) |
|---|---|---|---|
| **Proof (SPF / DKIM / DMARC)** | all three failed | DMARC / SPF / DKIM failed; DMARC checked another domain than the one shown | soft-fail, not set up, no results, a "pass" we couldn't confirm, mailing list, signed by a sending service, **DMARC confirms the sender** |
| **The name** | `"PayPal" <service@paypa1.com>` · a company name from free mail (`"PayPal Support" <x@gmail.com>`) · your own company from outside · another address in the name · a name word mixing alphabets | a brand via a sending service that doesn't mention it · a team name from free mail (`"IT Support" <x@gmail.com>`) · invisible characters | sent by a service for the company (`Upwind` via Comeet) |
| **The domain** | the same look-alike rules as links (`@paypa1.com`, `@upw1nd.io`) | brand in the name | sent from free mail |
| **Replies & bounces** | replies go to free mail while From is a company · replies go to a look-alike (`cornpany`) | replies go to another domain | replies to a help-desk service, bounces elsewhere, "on behalf of" |
| **Other** | | a fake "RE:" (no earlier email) · invisible characters in the subject · two From lines · unreadable address | two addresses in From |

The important details:
- **Can the SPF / DKIM / DMARC results be believed?** An attacker can write their own `dmarc=pass` line.
  We use only the **top** line and check **who wrote it** against the server that received the email
  (the top `Received: … by mx.google.com`). Unconfirmed → only **fails** are believed (a fake pass helps an
  attacker, a fake fail never does). Microsoft writes no name - its servers are known.
- **Addresses are read safely:** the raw header is split into name + address FIRST, then decoded - so an
  encoded `"Smith, John"` doesn't become two addresses. The CVE-2023-27043 address shape is pinned by a test.
- **Brands in names:** look-alike letters are undone twice - normally and **keeping capitals**, so `PayPaI`
  (capital i) is PayPal. A brand counts only when the rest of the name is **company words**:
  "Mizrahi Bank Support" → the bank; "Dana Mizrahi" → a person.
- **Free mail is never a brand's official address** (gmail.com belongs to Google, but Google never sends
  official mail from @gmail.com).
- **Sending services** (Mailgun, Amazon SES, Comeet, Greenhouse … - 34 in a list) are recognized, so a real
  company's newsletter or recruiting email isn't called a fake.
- **Mailing lists** can break DMARC innocently - but an attacker can add `List-Id` too, so a list only turns
  "all failed" from strong into medium; it never hides a failure.
- **The reply words** "RE / AW / SV / השב / 回复 …" in 17 languages.

### 5.7 The wording check (`backend/content_risk/`)

The **Wording** box at the top of the Content tab, and the found phrases **marked in yellow / orange** in
the text. English and Hebrew.

| Kind | English example | Hebrew example | Strength |
|---|---|---|---|
| Asks for card / ID / bank data / a code you got | send your card number, CVV | שלחו את מספר כרטיס האשראי | **strong** |
| Lottery / inheritance scam | won $1,500,000 USD in the international lottery | זכית ב-1,000,000 דולר בהגרלת הלוטו | **strong** |
| "You won" | you have won an iPhone, you are our lucky winner | מזל טוב! זכית באייפון | **strong** |
| A reward **+** "click here" (anywhere in the email) | your free gift is waiting … click here | המתנה שלך ממתינה … לחצו כאן | **strong** |
| Asks you to log in / confirm details | verify your account, your password expires | אמת את החשבון, הסיסמה שלך תפוג | medium |
| Threat | your account will be suspended, unusual sign-in activity | חשבונך יושעה, פעילות חשודה | medium |
| Money trick | our bank details have changed, gift cards + send the codes, pay in bitcoin, pay a small fee | פרטי חשבון הבנק שלנו השתנו | medium |
| Boss fraud | are you available? keep this between us | אתה זמין? שמרו את זה בינינו | medium |
| A reward alone | collect your bonus | קבלו את הבונוס שלכם | medium |
| Fake delivery | your package could not be delivered, customs fee unpaid | החבילה שלך לא נמסרה | medium |
| Hurry / generic greeting / "click here" | within 24 hours · Dear customer · click here | תוך 24 שעות · לקוח יקר · לחצו כאן | weak (notes) |

How it works:
- **Which text:** the subject, the Content tab's text, **and the HTML version** (an attacker can keep the
  plain text innocent and put the phishing in the HTML). Quoted lines (`> …`) and words inside web addresses
  are skipped. Only the email itself (attached emails are files).
- **Cleaning first**, so tricks can't hide words: lower-case and one form (`ｖｅｒｉｆｙ`), invisible
  characters removed (`pass<zero-width space>word`), Hebrew vowel marks removed, `v e r i f y` joined back. Each cleaned
  letter remembers where it came from - so the marks land on the **real** words, even after emoji.
- **The phrase lists** (`phrases_en.txt`, 65 lines; `phrases_he.txt`, 56 lines) use a tiny format:
  `verify|confirm ~ your ~ account|password` - `|` = or, `~` = up to 3 words between, `*` = any ending,
  `=` = no Hebrew prefix. Every English letter also matches its look-alikes (`acc0unt`, `pаssword`);
  every Hebrew word may carry up to 3 prefix letters (ו ה ב כ ל מ ש → `בחשבון`, `והחשבון`).
- **"Never" cancels a phrase** - "We will **never** ask for your password" isn't counted (Hebrew: לא / אין /
  מעולם). But a **condition** keeps it a threat: "**If** you do not verify your account, it will be closed".
- **Words that mix alphabets** (`PаyPal` → strong when it imitates a brand) and **invisible characters
  inside words** are found too; the innocent ones (emoji joiners, Hebrew direction marks, newsletter
  padding between words) are allowed.
- **False alarms avoided on purpose:** receipts ("card number ending in 1234"), signups ("confirm your email
  address"), marketing ("buy gift cards for the holidays"), legal footers ("this email is confidential"),
  newsletter footers ("log in to update your preferences", "היכנסו לאתר כדי לבטל"), Hebrew words with two
  meanings ("האמת" = the truth, "אשר" = which, "קוד קופון").

### 5.8 The attachment check (`backend/file_risk/`)

Each file in the Files tab gets a badge and reasons. Files are read **in memory only - never saved, opened
or run.** For each file: **is the name a trick? is it really what its name says? what is inside?**

| | Strong (High) | Medium | Weak |
|---|---|---|---|
| **The name** | `invoice.pdf.exe`, `setup.exe` / `.js` / `.lnk` / `.hta`, a hidden direction flip (`invoice<right-to-left flip>fdp.exe` shows as "invoiceexe.pdf") | disk image (`.iso`), macro document (`.docm`), archive (`.zip`) | |
| **The real type** (first bytes) | a program disguised as a PDF / picture / anything | another type than the name says (`photo.jpg` that is a ZIP, `.doc` that is RTF) | |
| **Word / Excel / PowerPoint** | macros · a remote template (downloads code when opened) · auto-run DDE fields · a program hidden inside | | |
| **Old .doc / .xls / .ppt** (light check) | | may contain macros · password-protected | |
| **PDF** | JavaScript · launches a program · a program hidden inside | another file inside · a form that sends what you type | locked parts |
| **ZIP** | a program inside (also ZIPs inside ZIPs, 3 deep) | password-protected · a disk image inside · too many files / too deep | |
| **HTML / SVG** | a fake login page (password field) · code in a picture · builds and downloads a file ("HTML smuggling") | code that hides or moves the page | |
| **Any file** | | | links inside (→ Links tab) · broken · **not fully checked** (a safety limit was reached) |

How it works:
- **"Magic bytes":** every file type starts with fixed bytes - `%PDF`, `PK` (ZIP, also .docx/.xlsx),
  `MZ`…`PE` (Windows program), `D0 CF 11 E0` (old Office) … (`file_signatures.json`). Pictures are one family:
  a `.png` that is really a JPEG is harmless. A text file that happens to start with "MZ" is not a program.
- **Word / Excel / PowerPoint** are ZIP files of XML - read with Python's built-in `zipfile`; macros =
  `vbaProject.bin` / Excel 4.0 macro sheets; remote templates and links from the "relationship" files.
  No XML parser is used (attacker XML can attack parsers - "billion laughs") - small limited searches.
- **PDF:** our own scanner, the way the well-known **pdfid** tool works - it searches the PDF's commands
  (`/JavaScript`, `/Launch`, `/EmbeddedFile`, `/SubmitForm`, `/URI`), unpacks compressed parts with strict
  limits, and undoes disguised names (`/J#61vaScript`) and escaped links. No PDF reader package (broken or
  booby-trapped PDFs can make readers hang).
- **ZIP:** only the **list of names** is read; the file count is read from the ZIP's last bytes **before**
  opening it; inner ZIPs are opened only if small and not "bombs".
- **One rule:** a password-protected ZIP says only "locked" (not also "an archive"), so it stays **Medium**.
- **Links inside PDF / Office files go to the Links tab** ("a link inside the file · report.pdf") and get the
  full link check.
- **Worst cases:** zip bombs and PDF bombs are cut by limits (and the file says "not fully checked"); a ZIP
  with 12,000 files isn't opened; 5,000 PDF parts; broken / empty / random files - never a crash, never slow.

### 5.9 The whole-email grade (`backend/verdict/`)

The four checks - **sender, wording, links, files** - become **one score 0-100 and one level**. Three ideas:
**a missing part never lowers the grade** (no files → judged by what is there), **every bad part adds risk**,
and **parts that tell one phishing story together add a bonus** - so a scam can be Very High with no link
and no file.

**Why not an average:** a CEO-fraud email (fake sender High + "buy gift cards" High, no links, no files)
would average to "Medium". The grade only adds; it never averages.

**1. Each part takes a share of what is left up to 100** (`grade_rules.py` - every number is there):

| The part's level | It takes |
|---|---|
| Medium | 30% of what's left |
| High | 60% |
| High with 2+ different strong signs | 70% |
| A **smoking gun** | 90% |
| Low, or missing | nothing |

One High part → 60. A Medium part on top takes 30% of the remaining 40 → 72. It can never pass 100.
Links and files: the part is as risky as its **worst** link / file - one bad link among 200 counts fully.

**2. The story bonus** (`stories.py`): phishing has three roles - the **disguise** (a fake sender), the
**lure** (wording that pushes you, Medium or more) and the **hook** (a risky link or file). Each complete
story adds **+10**, at most **+20**:
- **link phishing** = lure + a risky link
- **malware** = a risky file + (lure or disguise)
- **scam / CEO fraud** = disguise + lure - no link or file needed

**3. The level:** 80-100 **Very High** ("Phishing - dangerous") · 50-79 **High** ("Likely phishing") ·
25-49 **Medium** ("Suspicious - be careful") · 0-24 **Low** ("No warning signs found" - never "safe").
These match the part rules: one strong sign = 60 = High, one medium sign = 30 = Medium, two medium = 51 = High.

**Smoking guns - Very High by themselves:** a program disguised as a document, a double extension or a
direction flip in an attachment's name, a program hidden inside a document / PDF, a fake login page sent as a
file, "HTML smuggling" - and **a link or the sender on the list of known bad sites** (5.12), which also
comes first among the strongest signs.

**The only way DOWN - a trusted sender** (`trust.py`): the **wording** counts one level lower when ALL are true:
DMARC passed in results written by **your** mail server · the sender has no warning signs · no link or file
has warning signs · every clickable link goes to the sender's own site, a well-known brand (footer Facebook /
LinkedIn links) or a known mail service · the wording doesn't ask for card / ID / bank data.
A real raffle's "you won" → Medium; a password reset you asked for → Low. **It can't be abused:** a fake
"pass" isn't confirmed · a look-alike domain with a real DMARC already has a strong sender sign · a hacked
real account that links to the attacker's site fails "its own links" - each of these is a test.

**What it shows** (`score_email.py`): score, level, each part's level, the stories, **the 5 strongest signs**
(`top_reasons.py` - smoking guns first, then the strongest sign of EACH part before any second one, the same
sign only once), and **"Not checked"** (`coverage.py`) so a Low never looks more sure than it is: no headers
(pasted text) · SPF / DKIM / DMARC missing or unconfirmed · locked / not fully checked files · too many links ·
text cut · mostly pictures (we can't read pictures yet; invisible tracking pixels don't count) · an attached
email · a check that crashed (each check now leaves a "checkCouldNotRun" note) · nothing to check.

**The samples:** the PayPal phish 100 · risky attachments 96 · tricky file names 90 (a smoking gun) ·
links in text / HTML only 89 / 70 · normal attachments, newsletter, calendar invite 0 · pasted text 30 +
"the sender couldn't be checked".

**On the page - the grade card** (`frontend/result/verdict-card.js`), above the tabs, the first thing you see:
- **"⛔ VERY HIGH RISK · 94/100"**, a bar that fills in the level's colour, and what it means
  ("Phishing - dangerous: don't click, don't reply, don't open its files").
- **Why:** the stories ("a fake sender with wording that pushes you; …") and any notes.
- **A chip per part** - `[Sender High risk] [Wording Medium risk] [Links High risk] [Files -]`. Clicking one
  opens its tab (`verdict-chips.js`); the Links chip also sets the filter to the risky links. "-" = nothing
  to check, can't be clicked.
- **The strongest signs** - each with WHERE it is ("Links · link #2", "Files · invoice.pdf").
- **Not checked** - so a Low never looks more sure than it is.
- **Copy / Download** - the same summary the terminal script prints, links defanged (`tab-actions/verdict-text.js`).
- The card's colour (grey / yellow / orange / dark red) follows the level; it follows the language switch, turns
  right-to-left in Hebrew, and on a phone the buttons move to their own row. Everything goes in as plain text.

### 5.10 The command-line script (`backend/check_email.py` + `backend/cli/`)

The assignment's "a script that reads a text file and prints a summary":
```
$ ./dev/check-email.sh invoice.eml            (--language he · --json)
VERY HIGH RISK · 100/100 - Phishing - dangerous: don't click, don't reply, don't open its files
Why: it pushes you to act and gives you a risky link; a fake sender with wording that pushes you
  Sender     High risk      SPF, DKIM and DMARC all failed: …
  Wording    High risk      Asks you to log in or confirm your details: "verify your account"
  Links      High risk      1 of 1 links have warning signs
  Files      -              nothing to check
The strongest signs: …        Not checked: …
```
- It runs the **same** checks as the page (`split_email`), locally.
- Its words come from the page's own `texts.js` (`cli/page_texts.py`), so the two never disagree, in both languages.
- Every link it prints is **defanged** (`cli/defang.py`, the same rules as the page's Copy / Download).
- **The exit code is the level:** 0 Low · 1 Medium · 2 High · 3 Very High · 4 the file couldn't be read,
  so other scripts can act on it.

### 5.11 History + the activity log (`backend/database/`, `visitor/`, `email_history/`, `activity_log/` + `frontend/history/`, `frontend/activity/`)

The assignment's "History of actions", in two parts - and the data that "RDS stores and retrieves" in Part 2.

**Who is who - a cookie, no login** (`visitor/visitor_cookie.py`): the first visit gets a random ID (UUID) in a
cookie - `HttpOnly` (scripts can't read it), `SameSite=Lax` (other sites can't use it), `Secure` on https,
renewed on every visit. Every read, open and delete checks the owner: someone else's email ID answers
**404, exactly like an ID that doesn't exist**. A different browser (or cleared cookies) = a fresh History.

**The database - PostgreSQL, the same engine as RDS** (`database/`): one setting, `DATABASE_URL`, says where it
is (the Mac by default; RDS on AWS, password from Secrets Manager - never in git). A small pool of open
connections is reused. **Two database users ("least privilege"):** the setup (`setup_database.py`, run BEFORE
the app with the main user - on the Mac by `dev/start-database.sh`, on AWS by each server's startup) makes the
tables (`tables.sql`) and the app's own user `mail_detector_app`, and gives it EXACTLY read / add / delete rows
(SELECT, INSERT, DELETE - all the app ever does). The app connects only as that user, so even a break-in into the
app can't drop or change tables or make users. A lock lets two AWS servers set up one at a time; the password is
hashed (SCRAM) before it's sent, so the database's logs never see it. **If the database is down the scan still works** - it just isn't
saved, the page says so, and after one 2-second wait it isn't tried again for 15 seconds (scans stay fast).
The health check never touches the database, so a database problem can't make the load balancer drop both servers.

**Table `saved_emails` - one row per scanned email:**

| Column | What it holds |
|---|---|
| `id` | random UUID - can't be guessed |
| `visitor_id` | whose email (the cookie) |
| `scanned_at` | when - deleted after **60 days** |
| `file_name` | `invoice.eml`, empty when pasted (the page sends it in the `X-File-Name` header) |
| `sender`, `subject` | for the list, cut to 300 characters |
| `level`, `score` | the grade, for the badge |
| `result` | the **full result** (every tab opens again as it was; 1-5 KB each). Bigger than 10 MB → only the list line is kept. **The original email is not saved.** |

**Table `activity_log` - one row per action:** `id` (in order), `happened_at`, `visitor_id`, `action`, `email_id`
(emptied if that email is deleted - the row stays), `details` (small JSON: size, level, score, milliseconds,
error code), `server_name` (which EC2 - shows both servers working).

**The actions** (`activity_log/action_codes.py`): `emailUploaded` · `scanFinished` · `scanFailed` ·
`savedEmailOpened` · `savedEmailDeleted` · `historyCleared` · `exactLinkCopied` (a High-risk link copied
WITHOUT the safe `[.]` form - reported by the page, the only action it may report). Server events, log only:
`serverStarted` · `oldEmailsCleaned` · `databaseUnavailable`.

**Every action is written twice** (`activity_log/record_action.py`): a **JSON log line** (for CloudWatch Logs
Insights - `activity_log/json_log_format.py`) and a **table row** (for the page). **No email text, links or
addresses** in either. The log shows the visitor only as an 8-letter fingerprint - enough to follow one person,
useless as their cookie.

**The 60-day cleanup** (`database/delete_old_rows.py`) runs when the server starts and every 24 hours.

**The page:** a **History** button (top corner) opens a window with two tabs - **My emails** (badge, score, date,
subject, sender, file name; Open / Delete; Delete all) and **Activity** (each action as a sentence, newest first).
**Open** shows the saved email in the normal result screen - the grade card, every tab and the reader view work;
the Raw tab says the original isn't kept. The command-line script saves nothing (it has no browser / cookie).

### 5.12 The list of known bad sites (`backend/domain_lists/` + `dev/update-domain-lists.sh`)

**ONE plain text file** (`backend/domain_lists/data/bad-domains.txt`, 10.8 MB, **in git**) - no database (Ron:
"I don't want another DB" - and a plain list also suits a Gmail add-on later). Sorted A to Z, one bad name per
line. It goes into the Docker box with `backend/`, so both servers read the same list. **Nothing goes to the
internet while scanning**; the lists are downloaded only when Ron runs the refresh (Ron's choice: "a fixed list
+ a refresh command", e.g. the day before the demo; ~25 seconds).

```
# Mail Detector - the list of known bad sites. Made by ./dev/update-domain-lists.sh - don't edit it by hand.
# built on: 2026-11-27                         (+ the counts, the MIT notice)
0-amazon.weebly.com                            a bad name - one per line, each name once
hacked-shop.example 250000                     a "softer" site (below): + its place in Tranco
```

**ONE bad list - Phishing.Database** (Ron's choice: URLhaus taken out - it needed a secret key, and it lists
malware servers, not phishing). **The good list is Tranco; from Cisco Umbrella only its good hostnames are used**
(Ron's choice, "A"). Both are used only during the refresh - they test every "bad" name and are then thrown away
(22.7 MB downloaded, 58.8 MB unzipped, 0 MB kept); only the 268 ranks of the softer sites stay. Measured: Tranco
alone would leave 19 real hostnames Very High (`p.liadm.com`, `mc.yandex.ru` … pixels in normal newsletters),
Umbrella alone 106 - so Tranco is the main one and Umbrella the small extra. **Keep one** (Ron's idea): a name is left out when a
name above it is on the list too (`0046.paypal-merchant.ru` when `paypal-merchant.ru` is listed - the lookup
checks the name above anyway): 6,281 names. Not under a softer site - there the page's own line keeps it Very High.

| Source | What | License |
|---|---|---|
| **Phishing.Database** | 392,063 phishing domains that are **still active** (checked every hour) | MIT - its notice is at the top of the file |
| **Tranco** | THE GOOD LIST: the 1 million most visited sites (list `PY22J`) - top sites, their `www.`/`mail.` …, "well known"; only 268 ranks are kept | research list (its sources include CC BY-NC data - fine for this non-profit project) |
| **Cisco Umbrella** | the 1 million busiest **hostnames** - only its good hostnames, used ONLY by the safety filter, not kept in the file | free of charge |
| *URLhaus - NOT used* | malware servers (not phishing); needs a secret abuse.ch key - Ron's choice: Phishing.Database only | - |
| *OpenPhish - NOT used* | its free feed's terms allow personal use only - no "detection", nothing shown to others (checked 27 Nov) | - |

**The safety filter - a real site is never called bad** (measured 27 Nov: 321 of 392,063 dropped):

| Dropped because it is … | Examples |
|---|---|
| a top-100,000 site itself (74) | `gravatar.com`, `pastebin.com`, `bit.ly` |
| under a brand's own domain in `brands.json` (157) | `sites.google.com`, `l.instagram.com`, `docs.google.com` |
| a busy real hostname - Umbrella's top 100,000 (23) | `mc.yandex.ru`, `cdn.jotfor.ms`, `firebasestorage.googleapis.com` |
| a top site's own service name - `www.` / `mail.` / `cdn.` … (67) | `help.mail.ru`, `app.qonto.com` |

The first try ("drop everything under a top-100,000 site") dropped **52,436** - and 47,000 of them were real
phishing pages on free site builders (`x.weebly.com`, `x.000webhostapp.com`, `x.glitch.me`): the platform is
famous, the page isn't. So those stay.

**The grade** (Ron's choice: "a smoking gun, but softer for known sites"):
- **on the list → Very High** by itself - a link (also a picture or a script: an email that loads anything from
  a bad site is a bad sign) **or the sender's domain**. 99.9% of the list.
- **the whole site is on the list, and it is fairly well known** (Tranco 100,001 - 1,000,000) → **High**:
  maybe a real shop that was hacked and cleaned since. 268 names (0.1%).
- One page under a known site (`my-blog.blogspot.sn`) stays Very High.
- The reason names the list and its date, the bad name defanged:
  "on a list of known bad sites: 0-amazon[.]weebly[.]com (Phishing.Database, list from 27/11/2026)".
- No list installed → "Not checked: the list of known bad sites" (the scan still works).

**How it works:** the host AND every name above it, up to its owner (`login.secure.evil.com` → `secure.evil.com`
→ `evil.com`, never past the owner: an entry `x.pages.dev` never makes all of pages.dev bad). On the first scan
the file is read into memory **once, exactly as it is**, plus a small table of where each line starts. A lookup
is a **phone-book search**: open the middle line - is the name before it or after it? - then the middle of that
half … 19 steps find any name among 385,000. The file is made under a new name and swapped in at once (never
half a file). The downloads are untrusted text: every line is checked (a plain domain or IP only), limits in
`limits.py`.

**Measured 27 Nov with the real list** (the ways compared, each in a fresh process):

| Way | Memory per app copy | 50 links | Start-up |
|---|---|---|---|
| **The sorted text file, as it is (built)** | **+12 MB** (~24 MB a server, 2.4% of 1 GB) | **0.46 ms** | 20 ms |
| A JSON file loaded into Python (a set of names) | +82 MB | 0.015 ms | 38 ms |
| JSON with the 1 million good names too | +290 MB | 0.023 ms | 302 ms |
| The SQLite file (the first version) | +6 MB | 0.14 ms | - |

A whole email with 50 links: 19.9 ms with the list, 19.5 ms without - the list adds ~2%. A shorter list was
checked too: only 7.9% of the names would be caught by the brand check anyway - the other 92% are the list's
whole value, so every name is kept.

---

## 6. The grading rules (the same everywhere)

All four checks use **one** set of rules (`backend/risk_common/risk_levels.py`):

| Level | When |
|---|---|
| **High** | any **strong** finding, or **2 different medium** findings |
| **Medium** | 1 medium finding |
| **Low** | nothing else - weak findings are shown as notes but never raise the level |
| **Very high** | a link or the sender **on the list of known bad sites** (5.12). For the **whole email**: 80+ (5.9) |

We say **"Low", never "Safe"** - local checks can't prove something is safe, only that no warning signs were
found. A check that crashes is logged and skipped - the scan always finishes. Reasons are shown strongest
first, each with a coloured dot (strong / medium / weak).

---

## 7. Safety rules we keep

- **Never open, visit or download any link.** Links are only read as text.
- **No internet at all during a scan** - tested by blocking the network in the tests.
- **Never send a user's email or links to an outside service.**
- **Email data into the page only as plain text**; the reader view only in the locked frame (no scripts,
  no internet), never loosened.
- **Copied / downloaded links are defanged.**
- **Attachments are read in memory only** - never saved, opened or run.
- **Every limit in one file** (`limits.py`): size, time, parts, depth, links, ZIP entries, unpacking, PDF parts …
- **Test emails and files are fake** (`.example` domains, no real malware) - the repo may become public.

---

## 8. Outside packages - and why

| Package | Why |
|---|---|
| **FastAPI** 0.165.0 + **uvicorn** 0.54.0 | the web server: small, fast, gives the `/docs` test page for free |
| **URLExtract** 1.10.0 | a second opinion for links written without `http://` (with a budget - it is slow on junk) |
| **idna** 3.20 | other-alphabet web addresses, exactly as a browser reads them |
| **publicsuffixlist** 1.1.2.20261125 | who OWNS an address (the Public Suffix List inside the package - no internet) |
| **psycopg[binary]** 3.3.9 + **psycopg-pool** 3.3.3 | talks to PostgreSQL (the Mac and RDS) with plain SQL; the pool reuses connections and replaces broken ones |
| **pytest** 9.2.0 + **httpx** 0.28.1 | tests only (not needed on the server) |

Everything else is Python's own library: `email`, `zipfile`, `zlib`, `unicodedata`, `html.parser`, `re` …
**Not used on purpose:** a PDF reader (pypdf - can hang on booby-trapped PDFs; our scanner can't),
oletools (big; the light check was enough), an XML parser (attackable), a frontend framework (nothing to
build or explain), any AI service (it would mean sending the user's email out).

---

## 9. Tests

**Backend - 748 tests, all passing** (`./dev/run-tests.sh`, about 12 seconds; it starts PostgreSQL first -
the tests use their own `mail_detector_test` database, set up first, and then run as the LIMITED app user - so
every History test also proves its 3 rights are enough; and a TINY fake list of bad sites, example domains
only - never the real one, so the results never depend on the day of the last refresh):

| File | Tests | What it proves |
|---|---|---|
| `test_wording.py` | 120 | every phrase kind in English AND Hebrew, disguised words, "never" / "if", normal emails stay Low, marks land on the right words, worst cases |
| `test_link_risk.py` | 114 | every link trick → High / Medium; real look-alikes (`groups.google.com`, `pineapple.com`, Hebrew sites) stay Low; trackers hiding a real brand site stay Low, hiding a fake are still caught; Israeli look-alikes caught, the real Israeli sites and their neighbours (`clalbit.co.il`, `leumi.co.il`, `max.com`) Low |
| `test_domain_lists.py` | 36 | ONE line per name, sorted A to Z; only the softer sites keep a rank; keep one (and what it must NOT leave out); real sites never bad (each filter reason), pages on big platforms stay bad; the date + the MIT notice in the file; the lookup stops at the owner; Very High / High / the sender; no list or a broken one (no date, half a line, not ASCII) → "not checked"; the downloads' bad lines skipped, too big refused, a failed download says why; both languages; in git and in the box; the REAL file sorted and readable; fast |
| `test_links.py` | 77 | links are found in every place, read like a browser, unwrapped |
| `test_sender_risk.py` | 68 | sender tricks caught; sending services, people on Gmail, real replies stay Low; a fake "pass" is never believed |
| `test_verdict.py` | 66 | the whole-email grade: the design's example table; the promises tried on EVERY combination of the four parts (a worse part never lowers it, a missing part counts like a clean one, always 0-100); stories, smoking guns, ranking, "not checked"; the trust discount and every way to abuse it |
| `test_check_email.py` | 8 | the command-line script: exit code = level, no live link printed, Hebrew, JSON, missing / empty file |
| `test_attachments.py` | 67 | fake programs / macros / PDF scripts / booby-trapped ZIPs (built in the test), normal files stay Low, bombs |
| `test_reader_view.py` | 57 | 41 attack tricks - none survives the safe copy; links and pictures marked |
| `test_hard_cases.py` | 32 | worst-case emails: nesting, thousands of parts, garbage, damaged copies of every sample |
| `test_history.py` | 23 | the cookie (random, HttpOnly, a made-up one replaced); every scan saved, newest first, opens exactly as it was; another browser sees / opens / deletes NOTHING (404 like a missing ID); delete one / all; the 60-day cleanup; NUL characters saved safely; the database down → the scan still works, History says "unavailable", health stays ok |
| `test_database_setup.py` | 17 | the setup runs again safely and keeps the rows; the app user has EXACTLY read / add / delete on the 2 tables (extra rights given by hand are taken away); it can't create / drop / empty / change tables, add an index, make users or databases, or read the password table; a password is stored only as a SCRAM hash; the setup command says done / fails clearly |
| `test_activity_log.py` | 29 | uploaded → finished / failed; open / delete / delete-all recorded; the page may report only `exactLinkCopied` (no links, no other codes); someone else's email ID dropped; rows say which server; log lines are JSON with NO email content and no full visitor ID; ONE line per request (method, path without "?…", status, time, address, the browser's fingerprint - none without a cookie), the load balancer's successful health checks left out (a failing one and a crash stay in); a faked `X-Forwarded-For` is NOT believed (only our network's), and the box no longer trusts `*` |
| `test_content.py` · `test_headers.py` · `test_files.py` · `test_api.py` | 34 | the basics of each part and the API; every answer says which server answered (`X-Served-By`), and a strange server name can never break that header line |

**Browser tests - 230 checks, all passing** (208 in tests 4-14 + 22 for the grade card in test 15). Headless Chrome drives the real page: upload and
paste, English / Hebrew, every tab, Copy / Download, the reader view (no network request leaves),
link markers and the hover box, the Links filter, the Sender box, the Wording box and marks, the Files tab.
They also check that email content never becomes HTML in the page. The grade card's 28: level / score / bar /
stories / chips / signs on the phishing sample; each chip opens its tab (Links → the High filter); Copy text
(no live link); Hebrew; pasted text (sender "-", "not checked"); a Low email; an attachment named
`<img src=x onerror=…>` stays text; an error hides the card; no errors in the page.

**22 sample emails** in `backend/tests/sample_emails/` - one per hard case, all fake:
simple phishing · text + HTML + PDF · HTML only · Hebrew encoded · wrong charset · tricky file names ·
forwarded email · inline image · broken base64 · missing boundary · text around a photo · mailbox "From " line ·
calendar invite · raw 8-bit header · pasted body only · links in text · links in HTML · wrapped links ·
links in attachments · tracking pixels · **risky attachments** · **normal attachments**.

---

## 10. Decisions Ron made

| Topic | Decision |
|---|---|
| Frontend | plain HTML / CSS / JS, no framework - simple to deploy and to explain |
| Name | "Mail Detector", English + Hebrew |
| Risk | levels (Low / Medium / High / Very High), not a number; "Low", never "Safe" |
| Known bad sites | ONE fixed list + a refresh command Ron runs (not every day by itself); Phishing.Database (active) only - URLhaus taken out; the good list = Tranco's full 1 million (not the top 10,000 - Israeli banks rank 46,000-436,000) + only Umbrella's good hostnames; a new-domains list skipped (domain age waits for the remote service) |
| One copy | ONE plain text file, in git and in the box (not a database - not SQLite, not RDS, not ElastiCache): sorted, one line per name, read once into memory (+13 MB per app copy), a phone-book search (0.01 ms a link); "keep one" leaves out names a name above covers |
| A hit on the list | a smoking gun (Very High), softer (High) for a fairly well-known whole site; the top 100,000 never on it |
| The safety filter | drop only real sites (a top site, a brand's own, a busy hostname from Umbrella, a top site's service name) - not everything under a big site (that lost 47,000 real phishing pages) |
| Israeli brands | 25 added - only ones that flag no real site among Tranco's 1 million |
| Links | a filter by risk level; copy a link on click, never open it |
| Shared rules | move the shared building blocks to `risk_common/` |
| Sender | the same grading as links; a mailing list never hides a failure |
| Wording | a box + marks in the text; only the main email; "hurry" = a note only; everything in Hebrew too |
| Prizes | "you won" = High by itself; a reward alone = Medium; a reward + "click here" anywhere = High |
| PDF | our own scanner (no package) |
| Macros | High |
| Password-protected ZIP | Medium (HR and banks send payslips this way) |
| Old .doc / .xls | the light check (no extra package) |
| The whole-email grade | a score 0-100 + 4 levels (Low / Medium / High / Very High); it only adds, never averages |
| Trusted sender | lowers only the wording, one level, under strict conditions; card / ID / bank requests never |
| Smoking guns | Very High by themselves (disguised program, double extension, direction flip, program inside, fake login page, HTML smuggling) |
| Mostly pictures | a "couldn't read" note only, not a warning sign (QR codes later) |
| History - who | a random ID in a cookie, no login |
| History - what | the list line + the full result; not the original email |
| History - how long | 60 days, then deleted (emails AND activity) |
| History - where | PostgreSQL on the Mac now, RDS on AWS later |
| Activity log | uploaded / finished / failed / opened / deleted / delete all + `exactLinkCopied`; server events in the log only |
| Table names | `saved_emails` and `activity_log` |
| History window | a button → a window with "My emails" + "Activity" |
| The script | saves nothing (page only) |
| Git | Ron commits and pushes himself |
| AWS network | option B: the servers in PRIVATE subnets (no public address), one NAT for their trips out (~$1.20/day) |
| AWS guards | all in one file (`security-groups.tf`): anyone → 80 → load balancer → 8000 → servers → 5432 → database (with https on: CloudFront's addresses ONLY → 80) |
| Getting into a server | no SSH (port 22 closed) - Session Manager in the AWS website |
| https | OFF for now - AWS refused CloudFront ("your account must be verified" - a support case), so it's behind a switch (`setup.tf`: `https_through_cloudfront`, default false) and the site runs on plain http. When on: CloudFront in front (`terraform/https.tf`, 28 Nov): its own `https://…cloudfront.net` address with a free certificate - no domain to buy. Ron's choice: "the locked public door" - the load balancer stays public, but only CloudFront's addresses get in AND only with our secret header (the door key); not the fully private load balancer (a "VPC origin": safest, but AWS cleans up after it slowly, so `destroy` could fail in the live demo). Why now: Chrome warns before plain-http sites, and a Gmail add-on needs https |
| Terraform state | the local `terraform.tfstate` (gitignored - holds secrets); no shared S3 state |
| AWS database | RDS PostgreSQL 16, `db.t4g.micro`, 20 GB encrypted, private, SSL required, 1 day of backups (the Free plan refused 7) |
| Database zones | ONE (zone a) - two zones (Multi-AZ) isn't in the Free plan |
| Servers | an Auto Scaling group: always 2 (one per zone); a dead one is replaced by AWS by itself; `t4g.micro` |
| Updating the app | new code + `terraform apply` → a new box, and the servers are replaced ONE AT A TIME |
| After each AWS test | `terraform destroy` right away (cheapest; the PDF says to terminate resources) |
| Shipping the app | a **Docker box** on AWS's private shelf (ECR), not a zip or `git clone` (the repo must be private): the same tested box on every server, no package website needed when a server starts, ECR scans it for known security holes |
| The load balancer | an ALB in both public subnets, port 80 → the 2 servers on 8000; health check `/api/health` every 15 s (2 fails → off the list, 2 OKs → back); not sticky (the History is in the shared database); 30 s goodbye time; broken headers dropped; the Auto Scaling group uses ITS check, so a server whose app stops answering is replaced |
| Which server answered | `X-Served-By: <the EC2's ID>` on every answer - to watch the 2 servers take turns (not a secret, opens nothing) |
| Monitoring | CloudWatch only (AWS's own tools, as the PDF asks): ONE dashboard with a row per PDF question, 24 alarms (step 7: 10, step 7b: 14 more - Ron: "think on more things that will alert us"), logs kept 7 days, 7 saved searches |
| Alarm sensitivity | "balanced": each rings after a few minutes of CLEAR trouble (e.g. failed scans over 30% for 10 minutes, only with 20+ scans) - few false alarms |
| "One user sends too many" | counted per BROWSER (its cookie's fingerprint), with CloudWatch Contributor Insights: more than 300 requests a minute, 2 minutes in a row. Ron's choice over "per address" (robots without cookies aren't counted - the saved search shows addresses too) |
| The visitor's address | the app believes `X-Forwarded-For` only from our own network (the load balancer) and CloudFront's addresses - it used to trust `*`, so anyone could fake their address |
| The outside check | planned as a CloudWatch Synthetics robot every 15 minutes; DROPPED on 28 Nov (Ron's choice) - the Free plan allows AWS Lambda at most 512 MB, a robot needs at least 960 MB. A small Lambda check (fits in 512 MB) could replace it later |
| CPU above the free 10% | "unlimited" (never slowed down - better for availability) + an alarm when a server borrows more than 30 CPU credits (the extra would be charged) |
| All visitors together (a flood) | waits for a load test: its alarm (`traffic-high`) is set at ~70% of the measured limit |
| Alerts | NO email (Ron's choice): the alarms show red / green on the dashboard and in CloudWatch → Alarms |
| Memory + disk | the CloudWatch agent on each server (AWS can't see memory or disk without it), every minute, with CPU |
| App logs → CloudWatch | Docker's own `awslogs` setting on the server (the box still can't use the badge), one stream per server named by its ID; non-blocking, so the app never waits for CloudWatch |
| The database's log | to CloudWatch too: failed logins, errors, queries slower than 1 second - never the values in a query |
| Visit lines in the log | ours, in JSON, one per request (uvicorn's plain lines switched off); the successful health checks are left out (8 a minute per server would drown the real visits); failing ones stay |
| Database users | two ("least privilege"): the main user only sets up (tables + the app user); the app runs as `mail_detector_app` - only read / add / delete rows. Both passwords made by machines, kept in Secrets Manager, never in git or the state file |

---

## 11. Known limits (honest list)

- **No internet checks yet:** domain age, top-1M typosquatting, really proving DKIM signatures (needs DNS),
  live bad-link lists - planned for a remote service.
- **The list of known bad sites is as fresh as its last refresh** (`./dev/update-domain-lists.sh`): a phishing
  site made after it isn't on it, one taken down since still is. It knows **sites**, not single links: one bad
  page on a big shared site (`sites.google.com/view/…`) isn't on it - the safety filter keeps those sites off.
  It lists phishing sites only (Phishing.Database) - malware servers (URLhaus) were left out on purpose.
- **Hidden destinations:** a link shortener or redirect that only shows its target when visited can't be
  followed (we never visit links).
- **Locked files** (password-protected ZIPs / documents) can't be looked into; RAR / 7z aren't opened.
- **Text inside pictures** (and QR codes - "quishing") isn't read yet.
- **Wording** covers English and Hebrew, and the common wordings - not every possible sentence.
- **PDF:** text written on the page (not a real link) isn't read; rarer packings (LZW, ASCII85) aren't unpacked.
- **Attached emails** are listed and their links found, but not judged as a whole email yet.
- **A receiving server that adds no SPF/DKIM/DMARC results of its own** (and doesn't remove fake ones) can
  still be fooled.
- **Your-company look-alike:** an email to `name@company.com` calls `company.org` High - a false alarm for
  companies that own both (to review in the whole-email step).
- **Public rules:** if the repo is public, attackers can read our lists - local rules are one layer, not all.
- **A lure + a clean-looking link stays Medium:** "your parcel is waiting, pay the 2 EUR fee" + a brand-new
  domain with no tricks = 30. The link has no sign we can see locally, so there's no story bonus - only the
  future domain-age check can catch it.
- **A reply quoting an old phishing email:** the quoted links still count.
- **History is per browser:** another browser, a private window or cleared cookies start a fresh History
  (the old one is still deleted after 60 days). A login would fix that - not needed for now.
- **No rate limit** on scans or on the page's activity reports yet - on AWS a WAF rule / ALB can do that.
  A flood is now SEEN (the alarm `one-visitor-flooding`), but not stopped.
- **The busiest-browser count uses the cookie:** a robot that keeps no cookies (or sends a new one each time)
  isn't counted as one browser. Its address is in every request line (saved search 6), and `many-4xx` /
  `slow-answers` / `servers-cpu-high` still notice the effect. Counting per address is a one-line change.
- **No outside check:** the Synthetics robot was refused by the Free plan (Lambda at most 512 MB). The site is
  checked from inside (the load balancer, every 15 s) and by `dev/check-site.sh` from the Mac, not by AWS
  from the internet.
- **`cleanup-stopped` needs 25 hours** to have meaning - in our 1-hour tests it stays grey or green.
- **AWS: the database is in ONE zone** (the Free plan has no Multi-AZ): if that zone fails, the History is
  down until it's back (scans still work). The fix on a Paid plan: `multi_az = true` in `terraform/database.tf`.
- **AWS: backups only 1 day back** - the Free plan refuses more (`FreeTierRestrictionError`); a Paid plan allows
  up to 35 days (`backup_retention_period` in `terraform/database.tf`).
- **AWS: plain http for now** - https (CloudFront) is built but switched OFF: AWS refuses CloudFront on this
  account until it is verified (a support case). So the visitor cookie isn't `Secure` on AWS, and browsers may
  warn before opening the site. With the switch on, CloudFront → the load balancer is still plain http (the
  visitor ↔ CloudFront part is https; the load balancer has no certificate - that needs our own domain), but only
  our CloudFront can reach it (its guard + the door key). Fully private would be a "VPC origin" - not chosen: AWS
  cleans up after it slowly, so `terraform destroy` could fail in the live demo.
- **AWS: no alert emails** - an alarm only turns red on the dashboard; someone has to look. Adding email is one
  SNS topic + a subscription (the address in the gitignored `terraform.tfvars`).
- **AWS: app log lines can be lost** if CloudWatch can't take them for a while (non-blocking on purpose: the app
  never waits for its log). `sudo docker logs mail-detector` on the server still has them.
- **AWS: the agent's numbers start ~1-2 minutes after a server starts**, so a brand-new server's first minutes
  are missing from the memory / disk graphs.
- **Who sees whose History is guarded by the app** (`WHERE visitor_id = …` everywhere, tested), not by the
  database: the app user can read every row of the 2 tables. The database's row-level security could add a
  second lock - not needed now.
- **The visitor ID is stored as-is** in the database: whoever can read the database could act as that browser
  (the log only has a fingerprint). Storing a hash of it instead is a small later step.

---

## 12. What is left

1. **AWS (Part 2):** Terraform - 2 EC2 behind an ALB, RDS (PostgreSQL; `DATABASE_URL` + the password from
   Secrets Manager, a limited app user, `sslmode=require`), and CloudWatch (EC2 health, CPU, ALB requests,
   success / failure, the JSON logs via the CloudWatch agent), a dashboard and alarms; then `terraform destroy`
   (the $100 budget).
   **Ready so far (26 Nov):** the AWS CLI 2.42 and Terraform 1.17 are installed on the Mac; the region is
   **Stockholm (`eu-north-1`)** - the account is a new-style "project" (AWS Builder ID sign-in), and a project
   works in ONE region, chosen when it was created; sign-in is `aws login` with the Builder ID login + MFA
   (short-lived access - no keys on disk, no extra IAM user); the **Free plan only** - no card, no upgrade (the PDF's rule). The servers will use
   Amazon Linux 2023's own **Python 3.12**: all 668 tests pass on 3.12, and every package has a ready-made
   Linux build for both Intel (`t3`) and ARM (`t4g`) servers.
   **Step 3 - the network (26 Nov: built by Ron with `terraform apply`, checked in the website, then
   `terraform destroy` + checked that nothing is left):** `terraform/setup.tf` (the AWS add-on 6.74 - it
   understands `aws login` -, Stockholm, the tag `Project = mail-detector` on everything), `network.tf` (VPC
   10.0.0.0/16, 2 zones, 2 public + 2 private subnets, internet gateway, one NAT, routes, the default guard
   emptied) and `security-groups.tf` (the 3 guards). `terraform validate` passes.
   **Step 4 - the database (written 26 Nov, not built yet):** `terraform/database.tf` - RDS PostgreSQL 16 in
   zone a (private, SSL required, 1 day of backups, nothing left behind by destroy), the main user's password
   made and kept by AWS, and the app user's password made by Secrets Manager's password maker as an
   "ephemeral" value written "write-only" - so it's never in `terraform.tfstate`. Creating the app user and
   the tables happens in step 5 (the servers can reach the database; your Mac can't).
   **Step 5, part A - the Docker box (26 Nov, done on the Mac):** `Dockerfile` (Python 3.12.16 slim, ARM, user
   `mailapp` with no rights, AWS's database certificate inside, 2 copies of the app, a health check; NO secrets)
   + `.dockerignore` (an allow-list: only `backend/` + `frontend/`). The setup moved out of the app into
   `database/setup_database.py` (tables + the limited user), and the app connects only as `mail_detector_app` -
   on the Mac too. Checked: the box scans offline and read-only, saves to the database as the limited user,
   shows healthy, uses ~140 MB of memory (a t4g.micro has 1 GB). 685 tests pass.
   **Step 5, part B - the servers (26 Nov: built by Ron - 39 resources - tested, destroyed):** `container-registry.tf` (the ECR shelf: scan on
   push, names never reused, last 5 kept; the box's name = a fingerprint of its files, so `terraform apply` builds +
   uploads it with `push-image.sh` only when the code changed), `server-permissions.tf` (the badge: our box, our 2
   secrets, Session Manager), `servers.tf` (launch template + an Auto Scaling group of 2, replaced one at a time on
   new code), `server-startup.sh` (Docker → the box → the secrets → the setup as the main user → the app as the
   limited user, read-only, no special powers, the badge out of its reach), a free S3 path in `network.tf`.
   Checked: `terraform validate`; the checklist's steps 4-5 rehearsed on the Mac with the same docker commands.
   The app's logs go to CloudWatch in step 7 (Ron's choice); until then: `docker logs` through Session Manager.
   Tested on AWS by Ron through Session Manager: the box healthy, `/api/health` ok, a scan saved (the database,
   the setup and the limited user work on RDS over verify-full SSL), the box can NOT reach the badge (timed out).
   Two Free-plan / first-time lessons: RDS refused 7 days of backups (now 1); the very first Auto Scaling launch
   failed because AWS's own Auto Scaling helper role was 5 seconds old - Terraform now waits through such a
   hiccup (`ignore_failed_scaling_activities`).
   **Step 6 - the load balancer (26 Nov: built by Ron, tested, destroyed):** `load-balancer.tf` - the ALB in both
   public subnets (its guard: 80 in, only 8000 out to the servers), the target group (port 8000, health check
   `/api/health` every 15 s, 2 fails → off, 2 OKs → back, 30 s goodbye time) and the listener (80 → the target
   group); `outputs.tf` prints the website address. `servers.tf`: the Auto Scaling group puts its servers on the
   list, uses the load balancer's health check (a server whose APP stops answering is replaced), and the first
   apply waits until both are healthy (`min_elb_capacity = 2`), so "Apply complete" = the site works; a code
   update replaces a server only after the new one passes the check. The backend adds `X-Served-By` (which
   server answered). Checked: `terraform validate`, 687 tests. Expected `Plan: 42 to add`. About $0.85 a day more.
   **Step 7 - monitoring (26-27 Nov: built by Ron together with step 6 - 65 resources - tested, destroyed + checked):** three files -
   `monitoring-logs.tf` (3 log books kept 7 days: `/mail-detector/app` with one stream per server, `/mail-detector/startup`
   with each server's first-day checklist, the database's log; 4 counters from the app's JSON lines - scans finished /
   failed, app errors, database unreachable; 5 saved Logs Insights searches), `monitoring-alarms.tf` (10 alarms, each
   saying where to look first) and `monitoring-dashboard.tf` (dashboard `mail-detector`). The servers run the
   CloudWatch agent (CPU / memory / disk every minute + the checklist's log) and send the app's lines with Docker's
   `awslogs`; the badge may only WRITE into our 2 log books and send numbers named `MailDetector`. `outputs.tf`
   prints links to the dashboard, the logs and the alarms. `dev/send-traffic.sh` makes traffic for the graphs.
   Checked: 689 tests; `terraform validate`; the checklist rendered with fake values passes bash's check and the
   agent's settings are valid JSON; a fake `apply` with a mock AWS (nothing sent to AWS) builds everything - the
   dashboard has its 23 boxes, all 10 alarms, the per-server graphs. Expected `Plan: 65 to add` (42 + 23).
   Costs a few cents a day more (the agent's numbers above CloudWatch's free 10).
   Tested on AWS by Ron: the site and History through the load balancer, the 2 servers taking turns
   (`X-Served-By`), both healthy in the target group, the traffic script, every dashboard row, the log streams
   per server, the saved searches, Live Tail, and the break test (`docker stop` on one server → the site kept
   working on the other, `server-unhealthy` turned red, AWS replaced the server by itself, back to green).
   One fix on the way: AWS refused the dashboard at the first apply (3 graphs needed a "list of lists") - fixed,
   and the fake build now checks that rule. Seen in the logs: internet robots knocking on the public site
   (e.g. `/boaform/admin/formLogin?username=admin&psd=admin`, a home-router login with its factory password) -
   answered 404, logged with their real IP, counted as 4xx. Not every 4xx on the dashboard is our own.
   The whole setup costs about $3.10 a day while it runs (AWS's Stockholm price list): the NAT $1.10, the load
   balancer $0.58, the 3 public addresses $0.36, the 2 servers $0.41 + disks $0.04, the database $0.38 + storage
   $0.08, CloudWatch $0.07, the 2 secrets $0.03. Almost all of it is per hour, so destroy after every test.
   **Step 7b - more alarms (written 27 Nov, to be tested by Ron):** Ron asked "what will alert us, e.g. 50 emails
   a second?" - we listed everything that can go wrong and whether we'd know; he chose sections 1-4 (site up,
   speed and capacity, errors, the database), "balanced". 15 new alarms (25 in all):
   | Alarm | Rings when |
   |---|---|
   | `servers-missing` | fewer than 2 healthy servers for 15 minutes (AWS isn't fixing it by itself) |
   | `startup-failed` | a server's checklist printed `START-UP FAILED at step …` (`server-startup.sh` now says so) |
   | `app-restarting` | more than 12 app starts in 10 minutes (a crash loop; a deploy makes 4-8) |
   | `outside-check-failed` | the outside robot (every 15 minutes) failed 2 runs in a row |
   | `servers-disk-full` | a server's disk over 85% for 5 minutes |
   | `cpu-extra-cost` | a server borrowed more than 30 CPU credits for 15 minutes (the extra would be charged) |
   | `database-connections-high` | more than 40 connections for 5 minutes (we open at most 20; it allows ~80) |
   | `database-memory-low` | under 100 MB free for 10 minutes |
   | `one-visitor-flooding` | one browser over 300 requests a minute, 2 minutes in a row (a page load is ~65) |
   | `scans-failing` | over 30% of scans failed in 10 minutes (only with 20+ scans) |
   | `many-4xx` | over 100 4xx answers in 5 minutes, twice in a row (someone scanning the site) |
   | `database-slow-queries` | 5+ queries over 1 second in 5 minutes |
   | `database-login-failed` | 3+ failed database logins in 5 minutes (only our side can reach it) |
   | `cleanup-stopped` | no 60-day cleanup for 25 hours |
   | `database-event` | AWS reports a "failure" or "low storage" event for our database |
   New pieces: `monitoring-outside-check.tf` + `outside-check.js` (the Synthetics robot, its private bucket and
   small badge - not allowed to make a log book, so destroy leaves nothing behind), `monitoring-database-events.tf`
   (EventBridge → the log book `/aws/events/mail-detector-database`), in `monitoring-logs.tf` 6 more counters
   (app starts, cleanups, start-up failed, slow queries, failed logins, database problem events), the
   busiest-browsers rule (Contributor Insights) and 2 more saved searches; the dashboard grew to 31 boxes.
   The app now writes ONE JSON line per request (`backend/activity_log/log_every_request.py`, replacing
   `skip_health_check_lines.py` - uvicorn's plain lines are off), with the browser's fingerprint for the count.
   And a hole found on the way, closed: the box trusted every `X-Forwarded-For` (`*`), so a visitor could fake
   their address; now only our network's (`FORWARDED_ALLOW_IPS` from `server-startup.sh`). The servers' CPU mode
   "unlimited" is now written in `servers.tf` (it was AWS's hidden default). `terraform init` is needed once
   (the new "archive" add-on zips the robot's script). Checked: 695 tests; `terraform validate`; the fake
   `apply` (31 boxes, none overlapping, 25 alarms, 10 counters, 7 searches, the robot's zip, the network setting);
   the checklist's failure line tested 4 ways. Expected `Plan: 99 to add` (65 + 34). About $0.25 a day more
   (the robot ~$0.12, the extra alarms and counters).
   **Applied by Ron on 28 Nov:** the first apply stopped at the box (Docker Desktop was closed - opened, apply
   again); the second built everything but the OUTSIDE ROBOT: AWS refused it - the Free plan allows AWS Lambda
   at most 512 MB, and a Synthetics robot needs at least 960 MB. Ron chose to DROP it (its 2 files, its alarm,
   its dashboard box and the "archive" add-on): 24 alarms. The dashboard had waited for the robot, so it came
   with the next apply. `dev/check-site.sh` on AWS: everything ✓ - both servers answer and are healthy (zones
   a + b), a phishing sample → Very High, the bad-sites list inside the box, saved + read back from RDS, the
   lines in CloudWatch from both servers. `site-down` + `servers-missing` rang for the first ~2 minutes (they
   were made before the first numbers came, and "no numbers" counts as trouble for them, on purpose), then OK.

   **The PDF's 5 monitoring questions - where the answer is:**

   | Question | Answer |
   |---|---|
   | Are the EC2 instances healthy? | dashboard row 1: the load balancer's list (healthy / unhealthy), servers running vs wanted, EC2's machine check, app starts, start-up failures; alarms `server-unhealthy`, `site-down`, `servers-missing`, `startup-failed`, `app-restarting`; EC2 → Target Groups → Targets |
   | How much CPU / system resources? | row 2: CPU, memory, disk per server (the agent), CPU credits saved / borrowed, the database's CPU / connections / memory / storage; 8 alarms |
   | How many requests reach the load balancer? | row 3: requests per minute + the total for the time range + the 10 busiest browsers; alarm `one-visitor-flooding` |
   | Are requests succeeding or failing? | row 4: 2xx / 4xx / 5xx (ours and the load balancer's), answer time p50 / p95 / p99, scans finished / failed / % failed, the database's slow queries / failed logins / AWS's news; alarms `app-5xx`, `load-balancer-5xx`, `slow-answers`, `app-errors`, `scans-failing`, `many-4xx` + 4 for the database |
   | Where can the app's logs be viewed? | row 5 + CloudWatch → Log groups → `/mail-detector/app` (a stream per server = its `X-Served-By` ID), Logs Insights saved searches, Live Tail; still `docker logs` on the server |
2. **Bonus:** ElastiCache; a Gmail add-on.
3. **Later:** QR codes in pictures; the remote service (live bad-link lists, domain age, typosquatting against
   the top 1 million).
4. **Done 27 Nov - the list of known bad sites** (5.12): `backend/domain_lists/` + `./dev/update-domain-lists.sh`,
   25 Israeli brands; then switched from SQLite to ONE plain text file in git (no database) + "keep one";
   Phishing.Database only (URLhaus taken out); 748 tests. Not yet: seeing it on AWS (the next apply carries the
   file in the box).
5. **Written 27 Nov - the test tools for AWS** (Ron chose all four, shown in the README's "Test it on AWS"):
   one command per test, each says first what should happen, only ever our own site (`dev/our-aws-site.sh`
   refuses any other address), the account number never printed.
   - `dev/check-site.sh` - after `apply`: the site, BOTH servers answering (`X-Served-By`), the load balancer's
     list + the server group, a fake phishing sample → High / Very High, the list of known bad sites inside the
     box, saved + read back from History (then deleted), the lines in CloudWatch from both servers, the alarms
     (OK / ringing / waiting), the dashboard exists.
   - `dev/load-test.sh` + `dev/load_test.py` - scans at a steady speed in steps; each scan a new visitor (no
     cookie); a step "holds" with under 1% failed and the slowest 5% within 3 s; the answer: the limit, and
     70% of it for a future `traffic-high` alarm.
   - `dev/break-it.sh` - `stop-app` (Session Manager: `docker stop` on one server → `server-unhealthy`, AWS
     replaces it), `flood` (one browser, ~15 a second, 5 min → `one-visitor-flooding`), `bad-requests` (404s +
     empty emails, 11 min → `many-4xx`, `scans-failing`), `busy-cpu` (`nice -n 19 yes` on every CPU of one
     server, 13 min → `servers-cpu-high`). Every break ends by itself.
   - `dev/check-destroyed.sh` - after `destroy`: 29 direct questions to AWS (servers, load balancer, NAT +
     address, VPC, database + snapshots + backups, ECR, both passwords, alarms, dashboard, log books, saved
     searches, EventBridge, the robot + its program + bucket, IAM) + AWS's tag search. An unanswered question
     is ✗, never "nothing left".
   Checked on the Mac: `check-site.sh` and `load-test.sh` against the local app (all ✓); every AWS command and
   query checked by the AWS CLI itself (it refuses a wrong option or query before asking AWS). Not yet: run on AWS.
6. **Done 28 Nov - the test panel** (`dev/test-panel/` + `Test Panel.app`): the AWS test tools as buttons, so
   nothing has to be remembered or typed. Ron chose: a web page on the Mac, only the AWS test tools, in git,
   opened with a double-click, English only, an AWS / This Mac switch, and a Stop button.
   - A page at http://localhost:8002 with one card per tool: check-site, send-traffic (rounds), load-test
     (steps + seconds per step), break-it (which of the 4 breaks), check-destroyed. The output shows live,
     coloured like the terminal (✓ green, ✗ red, RINGING red), and its first line is the exact command - the
     same you would type.
   - **This Mac** runs check-site and load-test on http://localhost:8000; the AWS-only cards are switched off.
   - **One tool at a time.** **Stop** = Ctrl+C for the tool and everything it started (still running after
     5 s → terminate, 10 s → kill). break-it still waits for Enter - the panel shows **Start the break**.
   - **Safety:** the page sends only a tool's name + its options; `tool_commands.py` checks them and builds the
     command itself (no shell), so nothing else can run. The server listens only on 127.0.0.1, answers only
     to its own address (Host), and takes button presses only from its own page (Origin + JSON) - another
     website open in the browser can't press them. send-traffic gets our site from `dev/our-aws-site.sh` (the
     same "only our site" rule as the other tools).
   - Built-in Python only (no packages). Started in the background, the panel turns Ctrl+C back on for its
     tools (a background start makes every child ignore it - Stop would only work the hard way).
   Checked on the Mac: the safety refusals (wrong address / origin / form post / unknown tool / bad options),
   check-site on This Mac (all ✓), a load test stopped halfway ("Stopped.", exit 130), break-it's Enter + Stop
   with a stand-in script, the switch, and the double-click app. Not yet: run on AWS.
7. **Done 28 Nov - custom traffic** (`dev/custom-traffic.sh` + its card on the test panel): send-traffic.sh always
   sends the same "rounds"; for the monitoring demo Ron wanted to choose the traffic himself. Ron chose: a NEW
   script (send-traffic.sh stays), named options, both email folders, and a speed choice.
   - `--pages N` (200) · `--scans N` (200, saved to that browser's History) · `--missing N` (404) · `--empty N`
     (422 = a failed scan, errorEmptyFile) · `--minutes N` (spread evenly - a steady line on the graphs; 0 = as
     fast as one browser can, one at a time) · `--emails samples | test-mails` (22 fake / Ron's 50 realistic).
   - Mixed in a random order, as ONE browser (one cookie). Over 300 a minute → `one-visitor-flooding` may ring;
     it says so before it starts. Each number at most 2000, minutes at most 60 (more = the load test's job).
   - At the end: how many answers of each kind, code and server (000 = no answer → ✗, exit 1). Ctrl+C / Stop
     still prints the answers so far. Only our own site (`dev/our-aws-site.sh`) - AWS, or the Mac.
   Checked on the Mac: every wrong option refused with a clear sentence, a mixed run (200 / 404 / 422 as asked),
   test-mails, 6 requests spread over 1 minute (one every 10 s), no site (000 → ✗), Ctrl+C (the answers so far,
   exit 130), and the panel's card through its server (the command built, wrong boxes refused). Not yet: on AWS.
8. **Done 28 Nov - detection tested on fresh emails, then improved** (Ron: "make more mail, some knowing the rules
   to outsmart them, check them all, learn, then improve - all of it").
   - **The test:** 39 new emails in `test-mails/` - bad46-62 (written like real 2025-2026 campaigns), good6-13
     (normal), evade1-14 (written KNOWING the rules, each aimed at a gap). Result: the first 45 were 71% High,
     the fresh 17 only 29% - the rules had been tuned to the first set. 2 of the 13 good ones were false alarms.
   - **The fixes** (each with tests):
     1. trust only a WELL-KNOWN sender (a brand's own domain or Tranco's top 100,000 - `domain_lists/known_sites.py`,
        `known-sites.txt`, made by the refresh) and never free mail: a confirmed Gmail "CEO" and an attacker's
        own new domain with a real DMARC got the discount (0/100). From a trusted sender "call us" is normal
        (a real bank's fraud alert) - `grade_rules.NORMAL_FROM_TRUSTED` - so bad41 (PayPal abused) stays a miss.
        The list is searched like the bad list, as it is in memory: +1.8 MB per app copy (a Python set was 14 MB)
     2. `risk_common/fake_government.py`: a name with gov.il / gov-il that isn't under gov.il → strong
     3. brands.json: Hebrew sender names ("names": משטרת ישראל, בנק לאומי …) + Maccabi, Clalit, Leumit, Clal,
        Hilan, Salesforce, Okta, AliExpress (tried on Tranco's 1M); one brand's own domain never imitates another
     4. wording: fines / tolls / license fees, payroll account changes, mailbox-quota and quarantine scares,
        "money waiting - approve it", "pay the attached invoice today", Hebrew identification lures; a QR code +
        a login request → High (qrCodeLogin); "call us to cancel" scams (`content_risk/check_callback.py`);
        "> quoted" lines are read one level lower instead of skipped (fully, when a short new text asks to act)
     5. links: Google AMP and Bing redirects unwrapped + `link_risk/check_open_redirect.py`; links inside RTF files
     6. files: disk images (.iso .img) strong; an HTML file whose code sends you away strong; an SVG that is a link
        medium; .7z / .rar → "not checked: we open only ZIP"
     7. a message that is only a picture linking elsewhere → a wording sign (`content_risk/check_picture_message.py`)
     8. the 2 false alarms: "X via DocuSign" with Reply-To to X is normal; your company's name in a GitHub path
     9. THE SCOREBOARD `tests/test_test_mails.py`: every good one LOW, every bad / evade one at least MEDIUM,
        except a written list of known misses (each with why)
   - **After the fixes:** first 45: 37 High+ (was 32), 1 Low (was 7) · fresh 17: 12 High+ (was 5), 2 Low (was 9)
     · outsmart 14: 7 High+ (was 2), 0 Low (was 10) · good 13: all Low (2 false alarms gone).
   - **The honest measure:** 16 MORE emails (bad63-74, good14-17) written after the fixes and graded once, NOT
     tuned on: 6 of 12 High+, 1 Medium, 5 Low; all 4 good ones Low. The 5 misses are on the scoreboard's
     KNOWN_MISSES: a brand + product word as the sender's name ("Microsoft Teams", "Adobe Acrobat Sign"), a Hebrew
     prefix hiding a brand name ("לביטוח לאומי"), a meta refresh with no script, a crypto-scam opener.
   Tests: 921 (was 748).

8. **Built 28 Nov - https (CloudFront)** (`terraform/https.tf`). Why: Chrome now shows a warning page before a
   plain-http site (bad for the reviewers' first look), and a Gmail add-on needs https. Ron chose "the locked
   public door" (not a fully private load balancer), and runs `apply` himself.
   - **The door:** CloudFront gives the site `https://….cloudfront.net` with a free certificate (no domain to
     buy); `http://` is sent on to `https://` (301). Nothing is kept: every visit goes to our servers (answers
     are per browser; scans are POSTs), and error answers aren't kept either (CloudFront's default: 10 s).
     Cost $0 - CloudFront's always-free part (1 TB, 10 million visits a month).
   - **Two locks on the load balancer:** its guard lets in only CloudFront's addresses (AWS's own list,
     `com.amazonaws.global.cloudfront.origin-facing`), and its door on port 80 passes on only visits carrying
     our secret header `X-Origin-Verify` (the "door key": 40 random letters, made on the Mac by the `random`
     add-on, kept only in the state - not in git); anything else → 403. Someone else's CloudFront comes from
     the same addresses but doesn't know the key.
   - **The app** (2 small changes): the servers now also believe `X-Forwarded-For` from CloudFront's addresses
     (`believed_forwarders` in `servers.tf` → FORWARDED_ALLOW_IPS), so the log's `ip` is still the visitor's
     real address, never a fake; the cookie gets `Secure` from CloudFront's note `CloudFront-Forwarded-Proto`
     (the load balancer only sees CloudFront's plain http). The page itself: nothing (its addresses are short,
     `/api/...`).
   - **The tools:** `terraform output website` is the https address; `load_balancer` is the load balancer's own
     (closed) one. `our-aws-site.sh` accepts EXACTLY our https address (or localhost); `check-site.sh` checks
     https, http → https, and that a direct visit to the load balancer gets nothing; `check-destroyed.sh` asks
     about CloudFront too (30 questions - CloudFront is worldwide, so the Stockholm tag search can't see it).
   - **The first apply needs `destroy` → `apply`:** the load balancer's guard got a new description, and AWS
     can't change one in place - on a running site Terraform would get stuck deleting the old guard while the
     load balancer still uses it. CloudFront adds ~3-5 minutes to `apply` and ~5-15 to `destroy`.
   Checked: `terraform validate` + `terraform plan` (read-only: 7 to add, 5 to change, 4 to destroy), the new
   backend tests (the cookie behind CloudFront, the address CloudFront saw is the one believed), the site finder
   (our address / localhost / another CloudFront refused), check-site on the Mac (all ✓). Not yet: on AWS.

9. **Built 28 Nov - "How I built it" on the site** (Ron: reviewers may only look at the repo and never download
   the story). The same pages, now ALSO at `https://<the site>/how-i-built-it/`, and a **📖 How I built it**
   button at the top of the app (next to History, English + Hebrew, opens a new tab). The ZIP way in the README
   stays - it works after `destroy` too.
   - `backend/api/story_pages.py` serves the folder: `/how-i-built-it` → `/how-i-built-it/` (the pages' links
     are relative, so the address needs the "/"), `/how-i-built-it/` → `OPEN ME.html`, everything else as it is.
     No folder → no pages; the app works the same.
   - Into the box: `.dockerignore` lets `00 - HOW I BUILT IT/` in, the Dockerfile copies it (~12 MB, mostly
     screenshots - nothing for an 8 GB disk), and the box's fingerprint (`container-registry.tf`) counts its
     files, so a change to the story makes a new box.
   Checked: 3 new tests (served, the page's link, in the box), all 802 tests pass; a real server on the Mac:
   the home page, a chapter, the look, a screenshot, and all 97 links in the pages answer 200. Not yet: on AWS
   (the next `destroy` → `apply`).
10. **28 Nov - AWS refused CloudFront → an https switch, OFF.** The apply stopped at CloudFront: *"Your account
   must be verified before you can add new CloudFront resources. To verify your account, please contact AWS
   Support"* (403) - new accounts must ask first. Everything else was built, so the load balancer let in only
   CloudFront, which didn't exist: the site was unreachable. Ron's choice: a switch, plain http for now (no time
   for the support case yet), and the story's https parts kept but hidden.
   - **The switch:** `https_through_cloudfront` in `setup.tf` (default false). Off: no CloudFront, no door key,
     the guard lets in anyone on 80, the door forwards every visit, `website` = the load balancer's http
     address. On: everything from step 8. Switching either way is a normal `apply` - no destroy: the guard's
     description now fits both modes, and Terraform ignores a change to it (AWS can only rebuild a guard to
     change it, which gets stuck). The servers' setup is the same in both modes (they always trust CloudFront's
     addresses for `X-Forwarded-For`), so the switch doesn't replace them.
   - **The tools:** `our-aws-site.sh` accepts either address (exactly what terraform printed); `check-site.sh`
     shows one yellow line "plain http - https is switched off" instead of the 3 https checks.
   - **The story:** the https tab of chapter 10 and the CloudFront picture on the home page are still in the
     files, marked `hidden` (`sub-tabs.js` skips a hidden tab - also from the address; `journey.css`: hidden
     never shows). The README's picture is back to http.
   - **To turn https on later:** AWS Support → Create case → Account and billing, paste the error; after AWS
     verifies: the switch → true, `terraform apply`, and remove `hidden` from the 2 story parts (+ hide the http
     picture).
   Checked: `terraform validate` + `plan` (2 to add, 3 to change, 4 to destroy - no guard rebuild), the tools'
   site detection (the load balancer's http address, CloudFront, localhost), the story rendered (one picture,
   no https tab even with `#https`).
11. **Built 28 Nov - "Try an example" + a clear chosen file** (Ron: reviewers won't have phishing emails at hand;
   and "Chosen: name" was so small that some won't notice a file was chosen at all).
   - **The button** "No email at hand? Try an example", centred under the upload box → a window with 20 example
     emails (`frontend/examples/`): 15 phishing + 5 normal, MIXED, so the list doesn't give the answer away - and
     their file names neither (`kvish6-trip.eml`, not `bad20.eml`). Copied from `test-mails/`, picked to show
     different tricks (a 0 for an o, a link that shows apple.com, a Cyrillic "а", a bare IP, a short link, 4
     dangerous files, a bank-details scam, a targeted Okta mail, 4 in Hebrew) and real-vs-fake pairs of the same
     brand (Microsoft, Leumi, a supplier's invoice). Each row: the title (English + Hebrew), the language,
     "📎 with a file". Ron's choice: a click LOADS it (like a chosen file) - the visitor presses Scan.
   - **The chosen file** (`email-input/chosen-file-card.js`): the drop box turns green and shows a card - an
     envelope, the file name (big, as plain text), "4 KB · ✓ Ready - press Scan", and ✕ to remove it. The same for
     a chosen, dropped or example file. ("Chosen: {name}" is gone.)
   - `backend/tests/test_examples.py` (24 tests): the list matches the files, every title is in both languages,
     no file name gives the answer, each example is graded as it should (≥ High / Low, with the tests' tiny fake
     list - the rules alone), the 📎 tag is true, the server hands them out.
   Checked in headless Chrome (a script clicking through): the button, the window (20 rows), choosing one → the
   green card, Scan → Very High 100/100, Hebrew (right-to-left), ✕ → "No file chosen". All 947 tests pass.
12. **28 Nov - the load test on AWS** (`./dev/load-test.sh 10 25 50`, Ron's choice). The first run started while
   the servers were still being swapped after the apply: one server took the load, and the new one, still cold,
   answered "too complex" (the 10-second limit) - 10% failed; not a real result. The run after the swap:
   | Step | Sent | Failed | Normal | Slowest 5% | Servers |
   |---|---|---|---|---|---|
   | 10 a second | 600 | 0 | 113 ms | 182 ms | 300 / 300 |
   | 25 a second | 1,500 | 0 | 115 ms | 170 ms | 751 / 749 |
   | 50 a second | 3,000 | 0 | 113 ms | 204 ms | 1,499 / 1,501 |
   Every step held; the busiest server's CPU was at most ~62%; no alarm rang. So the limit is above 50 scans a
   second - the `traffic-high` alarm still needs a run with bigger steps. Learned: under heavy load the 10-second
   parse limit can turn a normal email into "too complex" (a performance point for the interview).
13. **28 Nov - the story's numbers updated**: 5 days (24-28 Nov), 32 commits, 947 tests, 91 AWS resources (the
   old 99 counted Terraform's whole list - with its 7 lookups and the box-building step), 24 alarms (was 25).
14. **28 Nov - the story's look + Ron's note + the README's "Start here"** (Ron's requests).
   - **Tabs:** the home page has NO tab bar any more (2 rows of tabs looked crowded) - its בקצרה cards lead into
     the chapters. Inside the chapters the tabs are ONE compact row (smaller pills; under 1380px the 2 group labels
     hide, the divider stays; a narrower window scrolls the row, the current chapter brought into view; a dropdown on
     phones as before). Checked in Chrome at 1280 / 1366 / 1440: one row, nothing cut.
   - **Ron's note** to the reviewers on the home page, in a bold highlighted box under the intro, replacing "את כל מה
     שאתם רואים פה כתבתי לבד…": his own words (only typos fixed), signed "תודה רבה, רון גולן".
   - **README "Start here":** the live address, "Try an example" → Scan, "📖 How I built it", and the http warning
     (click Continue to site - https is built but off until AWS verifies the account); the ZIP way after the review.
     The address changes on every rebuild - update it then (CLAUDE.md "Reminders").
