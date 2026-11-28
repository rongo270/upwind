// The chosen file, shown clearly inside the drop box: its name, its size and "Ready - press Scan", with a
// ✕ to remove it - so nobody misses that a file was chosen. The box turns green while a file is chosen.
// The file name is the visitor's data: it goes in as plain text only (textContent).
//
// Called by: email-input/file-picker.js (showChosenFileCard / hideChosenFileCard)
// Uses:      result/format-size.js (formatSize), language/translate.js (setTranslatedText)
import { formatSize } from "../result/format-size.js";
import { setTranslatedText } from "../language/translate.js";

export function showChosenFileCard(file) {
  document.getElementById("chosen-file-name").textContent = file.name;
  setTranslatedText(document.getElementById("chosen-file-details"), "chosenFileReady", { size: formatSize(file.size) });
  document.getElementById("chosen-file").hidden = false;
  document.getElementById("drop-zone").classList.add("has-file");
}

export function hideChosenFileCard() {
  document.getElementById("chosen-file").hidden = true;
  document.getElementById("drop-zone").classList.remove("has-file");
}
