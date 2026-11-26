// Everything under the Scan button: the info line (or an error), the grade card for the whole email,
// the reading warnings, and the five result tabs — Headers, Content, Links, Files, Raw. Each tab has its own file here.
//
// Called by: scan/scan-button.js (showFileResult / showPastedResult / showError),
//            scan/scan-mode.js (hideResult), history/open-saved-email.js (showSavedResult)
// Uses:      verdict-card.js (the grade card), one file per tab (headers-tab.js, content-tab.js, links-tab.js, files-tab.js, raw-tab.js),
//            check-box.js (the Sender box on the Headers tab, the Wording box on the Content tab),
//            warnings-list.js, current-result.js (so Copy / Download and the reader view can use the result)
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";
import { showWarnings, hideWarnings } from "./warnings-list.js";
import { hideVerdictCard, showVerdictCard } from "./verdict-card.js";
import { showHeadersTab } from "./headers-tab.js";
import { showCheckBox } from "./check-box.js";
import { showContentTab } from "./content-tab.js";
import { showLinksTab } from "./links-tab.js";
import { showFilesTab } from "./files-tab.js";
import { showRawTab } from "./raw-tab.js";
import { forgetResult, rememberResult } from "./current-result.js";

// "File: invoice.eml · 12 KB" + the split email.
export function showFileResult(file, rawText, email) {
  showLine("resultFile", { name: file.name, size: formatSize(file.size) }, false);
  showEmailDetails(email, rawText, file.size);
  rememberResult({ email, rawText, file });
}

// "Pasted email (1,240 characters)" + the split email.
export function showPastedResult(rawText, email) {
  showLine("resultPasted", { count: rawText.length.toLocaleString("en-US") }, false);
  showEmailDetails(email, rawText, rawText.length);
  rememberResult({ email, rawText, file: null });
}

// An email opened from History: "From your History: invoice.eml · scanned 26/11/2026, 10:42" + its result.
// The original email isn't kept, so the Raw tab says so (rawText = null).
export function showSavedResult(saved, when) {
  if (saved.fileName) showLine("resultSavedFile", { name: saved.fileName, when }, false);
  else showLine("resultSavedPasted", { when }, false);
  const email = { ...saved.result, savedId: saved.id };
  showEmailDetails(email, null, 0);
  rememberResult({ email, rawText: null, file: null, savedFileName: saved.fileName });
}

// A red error line, and nothing else.
export function showError(key, values = {}) {
  showLine(key, values, true);
  hideVerdictCard();
  hideWarnings();
  document.getElementById("result-details").hidden = true;
  forgetResult();
}

// Hides the whole result (used by "Scan another email").
export function hideResult() {
  document.getElementById("result").hidden = true;
  document.getElementById("result-details").hidden = true;
  hideVerdictCard();
  hideWarnings();
  forgetResult();
}

function showEmailDetails(email, rawText, rawSize) {
  showVerdictCard(email.verdict);    // → verdict-card.js
  showWarnings(email.warnings);      // → warnings-list.js
  showHeadersTab(email.headers);     // → headers-tab.js
  showCheckBox("sender-check", email.sender);    // → check-box.js
  showContentTab(email.content, email.wording);  // → content-tab.js
  showCheckBox("wording-check", email.wording);  // → check-box.js
  showLinksTab(email.links);         // → links-tab.js
  showFilesTab(email.files);         // → files-tab.js
  showRawTab(rawText, rawSize);      // → raw-tab.js
  document.getElementById("result-details").hidden = false;
}

function showLine(key, values, isError) {
  const line = document.getElementById("result-line");
  setTranslatedText(line, key, values);
  line.classList.toggle("is-error", isError);
  document.getElementById("result").hidden = false;
}
