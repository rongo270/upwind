// The "As the reader sees it" window: the email shown like a mail app shows it — safely.
//   - the server makes a safe copy of the email (backend/reader_view/make_reader_view.py)
//   - it is shown in a locked frame (reader-frame.js), with pictures from the internet blocked
//   - every link gets a small number tag (link-markers.js), every tracking pixel a visible badge
//     (picture-markers.js) — the "Show link markers" switch turns them on and off;
//     a short line counts the links, the ones with warnings, and the tracking pixels
//   - hovering or clicking a link shows where it really goes (link-hover-box.js)
// The window opens over the page; X, Escape or a click outside it closes it.
//
// Called by: main.js (setupReaderView)
// Uses:      result/current-result.js (the last scan), reader-frame.js, link-markers.js,
//            picture-markers.js, link-hover-box.js
import { getCurrentResult } from "../result/current-result.js";
import { setTranslatedText } from "../language/translate.js";
import { emptyFrame, showInLockedFrame } from "./reader-frame.js";
import { countMarkedLinks, setLinkMarkersVisible } from "./link-markers.js";
import { countTrackingPixels, setPictureMarkersVisible } from "./picture-markers.js";
import { hideLinkBox } from "./link-hover-box.js";

// Header name → its label in language/texts.js (only the ones a mail app shows on top)
const SHOWN_HEADERS = { "From": "hFrom", "To": "hTo", "Cc": "hCc", "Subject": "hSubject", "Date": "hDate" };

export function setupReaderView() {
  document.getElementById("open-reader-view").addEventListener("click", openReaderView);
  document.getElementById("reader-view-close").addEventListener("click", closeReaderView);
  document.getElementById("reader-view-markers").addEventListener("change", applyMarkersSwitch);
  document.getElementById("reader-view").addEventListener("click", (event) => {
    if (event.target.id === "reader-view") closeReaderView(); // a click on the dark area outside the window
    else hideLinkBox();                                        // a click anywhere else un-pins the box
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !document.getElementById("reader-view").hidden) closeReaderView();
  });
}

function openReaderView() {
  const result = getCurrentResult();  // → result/current-result.js
  if (!result) return;
  const { email } = result;

  fillHeaders(email.headers.main);
  fillFileNames(email.files);
  document.getElementById("reader-view-markers").checked = true;  // markers are on when the window opens

  const frame = document.getElementById("reader-view-frame");
  const hasMessage = email.readerView.kind !== "none";
  frame.hidden = !hasMessage;
  document.getElementById("reader-view-controls").hidden = !hasMessage;
  document.getElementById("reader-view-empty").hidden = hasMessage;
  if (hasMessage) {
    showInLockedFrame(frame, email.readerView.html, email.links, {   // → reader-frame.js
      onEscape: closeReaderView,
      onReady: (page) => showCounts(countMarkedLinks(page, email.links), countTrackingPixels(page)),
    });
  }

  document.getElementById("reader-view").hidden = false;
  document.body.classList.add("has-open-window");  // the page behind doesn't scroll
  document.getElementById("reader-view-close").focus();
}

function closeReaderView() {
  hideLinkBox();
  emptyFrame(document.getElementById("reader-view-frame"));
  document.getElementById("reader-view").hidden = true;
  document.body.classList.remove("has-open-window");
  document.getElementById("open-reader-view").focus();
}

// The "Show link markers" switch: the number tags AND the tracking-pixel badges.
function applyMarkersSwitch() {
  const page = document.getElementById("reader-view-frame").contentDocument;
  if (!page) return;
  const visible = document.getElementById("reader-view-markers").checked;
  setLinkMarkersVisible(page, visible);     // → link-markers.js
  setPictureMarkersVisible(page, visible);  // → picture-markers.js
}

// "9 links in the message · 2 high risk · 3 medium risk · 1 tracking pixel"
function showCounts({ count, high, medium }, pixels) {
  document.getElementById("reader-view-pixels").hidden = pixels === 0;
  const pixelsText = document.getElementById("reader-view-pixels-text");
  if (pixels === 1) setTranslatedText(pixelsText, "readerOnePixel");
  else if (pixels > 1) setTranslatedText(pixelsText, "readerPixels", { count: pixels });

  const total = document.getElementById("reader-view-link-total");
  if (count === 0) setTranslatedText(total, "readerNoLinks");
  else if (count === 1) setTranslatedText(total, "readerOneLink");
  else setTranslatedText(total, "readerLinkCount", { count });

  document.getElementById("reader-view-high").hidden = high === 0;
  setTranslatedText(document.getElementById("reader-view-high-text"), "countHighRisk", { count: high });
  document.getElementById("reader-view-medium").hidden = medium === 0;
  setTranslatedText(document.getElementById("reader-view-medium-text"), "countMediumRisk", { count: medium });
}

// From / To / Subject / Date on top, like a mail app.
function fillHeaders(mainHeaders) {
  const list = document.getElementById("reader-view-headers");
  list.replaceChildren();
  for (const header of mainHeaders) {
    const key = SHOWN_HEADERS[header.name];
    if (!key) continue;
    const term = document.createElement("dt");
    setTranslatedText(term, key);
    const value = document.createElement("dd");
    const isolated = document.createElement("bdi");
    isolated.textContent = header.value;  // plain text, never HTML
    value.append(isolated);
    list.append(term, value);
  }
}

// "📎 Attachments: invoice.pdf, notes.txt" under the message (not the pictures shown inside it).
function fillFileNames(files) {
  const box = document.getElementById("reader-view-files");
  const attached = files.filter((file) => !file.inline);
  box.hidden = attached.length === 0;
  const names = document.getElementById("reader-view-file-names");
  names.textContent = attached.map((file) => file.name).join(", ");
}
