// The small Copy and Download buttons at the top of every result tab.
// The buttons are in index.html: <button class="tab-action" data-action="copy|download" data-tab="…">
//   Copy     → the tab as plain text on the clipboard (links defanged)
//   Download → the same as a .txt file; on the Raw tab: the original email file, unchanged
//
// Called by: main.js (setupTabActions)
// Uses:      result/current-result.js (what was scanned), tab-text.js (the text),
//            copy-to-clipboard.js, download-file.js, button-feedback.js ("Copied ✓")
import { getCurrentResult } from "../result/current-result.js";
import { textForTab } from "./tab-text.js";
import { copyToClipboard } from "./copy-to-clipboard.js";
import { downloadBlob, downloadText } from "./download-file.js";
import { showButtonDone } from "./button-feedback.js";

export function setupTabActions() {
  document.querySelectorAll(".tab-action").forEach((button) => {
    button.addEventListener("click", () => runAction(button));
  });
}

async function runAction(button) {
  const result = getCurrentResult();  // → result/current-result.js
  if (!result) return;
  const tab = button.dataset.tab;

  if (button.dataset.action === "copy") {
    const copied = await copyToClipboard(textForTab(tab, result));  // → tab-text.js, copy-to-clipboard.js
    showButtonDone(button, copied ? "copied" : "copyFailed");  // → button-feedback.js
    return;
  }

  if (tab === "raw" && result.file) {
    downloadBlob(result.file, result.file.name);  // the original email, byte for byte
  } else {
    downloadText(textForTab(tab, result), fileNameFor(tab, result));  // → download-file.js
  }
}

// invoice.eml → invoice-links.txt;  pasted text → pasted-email-links.txt
// (an email opened from History keeps its file name: savedFileName)
function fileNameFor(tab, result) {
  const name = result.file?.name ?? result.savedFileName;
  const base = name ? name.replace(/\.[^.]*$/, "") : "pasted-email";
  return tab === "raw" ? `${base}.txt` : `${base}-${tab}.txt`;
}
