// Switches the page between its two modes:
//   input  - choose or paste an email, then press Scan (how the page starts)
//   result - only the result shows, with two ways back to the start:
//            "Scan another email" at the bottom, and a small "New email" at the top, next to History
// Both clear the page and start fresh (the scan stays in the History - history/).
import { clearChosenFile } from "../email-input/file-picker.js";
import { clearPastedText } from "../email-input/paste-box.js";
import { hideResult } from "../result/show-result.js";
import { openTab } from "../tabs/tabs.js";

const NEW_EMAIL_BUTTONS = ["new-email-button", "new-email-top-button"]; // bottom + top (index.html)

export function setupScanMode() {
  for (const id of NEW_EMAIL_BUTTONS) {
    document.getElementById(id).addEventListener("click", startNewEmail);
  }
}

// Called after a successful scan (or opening a saved email): hide the input, show the two buttons.
export function switchToResultMode() {
  document.getElementById("email-input-area").hidden = true;
  showNewEmailButtons(true);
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
  showNewEmailButtons(false);
  window.scrollTo({ top: 0 });
}

function showNewEmailButtons(show) {
  for (const id of NEW_EMAIL_BUTTONS) {
    document.getElementById(id).hidden = !show;
  }
}
