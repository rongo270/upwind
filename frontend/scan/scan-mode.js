// Switches the page between its two modes:
//   input  — choose or paste an email, then press Scan (how the page starts)
//   result — only the result shows, with a "Scan another email" button at the bottom
// "Scan another email" clears the page and starts fresh (the scan stays in the History — history/).
import { clearChosenFile } from "../email-input/file-picker.js";
import { clearPastedText } from "../email-input/paste-box.js";
import { hideResult } from "../result/show-result.js";
import { openTab } from "../tabs/tabs.js";

export function setupScanMode() {
  document.getElementById("new-email-button").addEventListener("click", startNewEmail);
}

// Called after a successful scan: hide the input, show the "Scan another email" button.
export function switchToResultMode() {
  document.getElementById("email-input-area").hidden = true;
  document.getElementById("new-email-button").hidden = false;
  window.scrollTo({ top: 0 });
}

// Back to the start, like the first time the page opened.
function startNewEmail() {
  clearChosenFile();
  clearPastedText();
  hideResult();
  openTab("input-tabs", "upload");
  openTab("result-tabs", "headers");

  document.getElementById("email-input-area").hidden = false;
  document.getElementById("new-email-button").hidden = true;
  window.scrollTo({ top: 0 });
}
