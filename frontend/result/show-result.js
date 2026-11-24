// Everything under the Scan button: the info line (or an error), the reading warnings,
// and the five result tabs — Headers, Content, Links, Files, Raw. Each tab has its own file here.
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";
import { showWarnings, hideWarnings } from "./warnings-list.js";
import { showHeadersTab } from "./headers-tab.js";
import { showContentTab } from "./content-tab.js";
import { showLinksTab } from "./links-tab.js";
import { showFilesTab } from "./files-tab.js";
import { showRawTab } from "./raw-tab.js";

// "File: invoice.eml · 12 KB" + the split email.
export function showFileResult(file, rawText, email) {
  showLine("resultFile", { name: file.name, size: formatSize(file.size) }, false);
  showEmailDetails(email, rawText, file.size);
}

// "Pasted email (1,240 characters)" + the split email.
export function showPastedResult(rawText, email) {
  showLine("resultPasted", { count: rawText.length.toLocaleString("en-US") }, false);
  showEmailDetails(email, rawText, rawText.length);
}

// A red error line, and nothing else.
export function showError(key, values = {}) {
  showLine(key, values, true);
  hideWarnings();
  document.getElementById("result-details").hidden = true;
}

// Hides the whole result (used by "Scan another email").
export function hideResult() {
  document.getElementById("result").hidden = true;
  document.getElementById("result-details").hidden = true;
  hideWarnings();
}

function showEmailDetails(email, rawText, rawSize) {
  showWarnings(email.warnings);
  showHeadersTab(email.headers);
  showContentTab(email.content);
  showLinksTab(email.links);
  showFilesTab(email.files);
  showRawTab(rawText, rawSize);
  document.getElementById("result-details").hidden = false;
}

function showLine(key, values, isError) {
  const line = document.getElementById("result-line");
  setTranslatedText(line, key, values);
  line.classList.toggle("is-error", isError);
  document.getElementById("result").hidden = false;
}
