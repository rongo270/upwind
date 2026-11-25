// The small Copy and Download buttons at the top of every result tab.
// The buttons are in index.html: <button class="tab-action" data-action="copy|download" data-tab="…">
//   Copy     → the tab as plain text on the clipboard (links defanged)
//   Download → the same as a .txt file; on the Raw tab: the original email file, unchanged
//
// Called by: main.js (setupTabActions)
// Uses:      result/current-result.js (what was scanned), tab-text.js (the text),
//            copy-to-clipboard.js, download-file.js
import { getCurrentResult } from "../result/current-result.js";
import { setTranslatedText } from "../language/translate.js";
import { textForTab } from "./tab-text.js";
import { copyToClipboard } from "./copy-to-clipboard.js";
import { downloadBlob, downloadText } from "./download-file.js";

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
    showDone(button, copied ? "copied" : "copyFailed");
    return;
  }

  if (tab === "raw" && result.file) {
    downloadBlob(result.file, result.file.name);  // the original email, byte for byte
  } else {
    downloadText(textForTab(tab, result), fileNameFor(tab, result));  // → download-file.js
  }
}

// invoice.eml → invoice-links.txt;  pasted text → pasted-email-links.txt
function fileNameFor(tab, result) {
  const base = result.file ? result.file.name.replace(/\.[^.]*$/, "") : "pasted-email";
  return tab === "raw" ? `${base}.txt` : `${base}-${tab}.txt`;
}

// "Copied ✓" for a moment, then back to "Copy".
function showDone(button, key) {
  const label = button.querySelector("[data-i18n]");
  button.dataset.labelKey ??= label.dataset.i18n;
  setTranslatedText(label, key);
  button.classList.add("is-done");
  clearTimeout(button.doneTimer);
  button.doneTimer = setTimeout(() => {
    setTranslatedText(label, button.dataset.labelKey);
    button.classList.remove("is-done");
  }, 1500);
}
