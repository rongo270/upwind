# Upwind home assignment — Mail Detector (phishing detector)

Ron's home assignment for the Upwind "Cloud Monitoring Engineer" job: an email phishing
detector with a simple web UI, later deployed on AWS with Terraform (2 EC2 behind an ALB,
RDS, CloudWatch). The full task is the PDF in this folder.

## Ron's #1 rule: structure

The program must be divided and structured as well as possible. Ron must always know
**where to look** for any feature and **where each function lives** — e.g. "email upload"
has one obvious place, and everything about it is there.

- **One feature = one folder.** Everything about that feature lives inside it — its JS and its CSS.
- **One job per file.** The file name says what it does (`file-picker.js`, not `utils.js`).
- **Clear function names** that say what they do (`getChosenFile`, not `handle`).
- **Import straight from the file that has the function** (ES modules, no re-exports),
  so every import line tells you exactly where a function lives.
- **`main.js` is the table of contents**: it only turns each part of the page on.
- **Every file starts with a 1–2 line comment** saying what it is for.
- **No "misc", "utils", "helpers" dumping grounds.**
- **All page text lives in `frontend/language/texts.js`**, always in both English and Hebrew.
  Never write page text straight into JS — use `setTranslatedText` so it follows the language switch.
- **Keep the map below up to date** whenever a file is added, moved or removed.

## How we work

- Go slowly, one small step at a time. **Ask Ron questions before starting each step.**
- Explain in simple English. Ron wants to understand every piece.
- Never commit or push — Ron does that himself.

## Where things are

```
job/
├── CLAUDE.md                     this file — rules + map
├── Mail Detector.app             double-click → runs dev/open-app.sh
├── .gitignore                    keeps secrets, Terraform state and the PDF out of git
├── dev/                          tools for running the project on Ron's Mac
│   ├── open-app.sh               starts the local server if needed, opens http://localhost:8000
│   └── serve-frontend.py         tiny local server for frontend/ (no caching)
└── frontend/                     the web page (plain HTML/CSS/JS, no framework)
    ├── index.html                page layout only
    ├── main.js                   table of contents: turns on each part of the page
    ├── base.css                  page-wide look (font, background, card)
    ├── language/                 English / Hebrew
    │   ├── texts.js              EVERY text on the page, EN + HE
    │   ├── translate.js          puts the right-language text into the page (setTranslatedText)
    │   ├── language-switch.js    the EN | עב button + remembers the choice
    │   └── language-switch.css
    ├── email-input/              how the user gives us an email
    │   ├── tabs.js               "Upload file" / "Paste text" tabs (getActiveTab)
    │   ├── file-picker.js        choose or drop a .txt/.eml file (getChosenFile)
    │   ├── paste-box.js          the paste text box (getPastedText)
    │   ├── read-email-file.js    reads the text inside a chosen file (readEmailFile)
    │   ├── get-email-input.js    gives back the file + its text, or the pasted text, or what's missing (getEmailInput)
    │   └── email-input.css
    ├── scan/                     the Scan button — the real phishing check will start here
    │   ├── scan-button.js
    │   └── scan-button.css
    └── result/                   what shows under the Scan button
        ├── show-result.js        the info line: showFileResult / showPastedResult / showError
        ├── email-content.js      the box with the email's raw text (cut to 200 KB for big emails)
        ├── format-size.js        bytes → "12 KB" / "1.4 MB" (formatSize)
        └── result.css
```

Planned, not built yet: `backend/` (server + phishing checks), `terraform/` (AWS).
When the backend exists it will serve `frontend/` itself, and `dev/serve-frontend.py` can go.

## How to run

Double-click **Mail Detector.app**, or run `./dev/open-app.sh`. It opens http://localhost:8000.
The server keeps running in the background; stop it with `pkill -f serve-frontend.py`.
