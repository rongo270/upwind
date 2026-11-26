// The Raw tab: the email exactly as it is in the file (or as it was pasted).
// Very big emails are cut to the first 200 KB so the page stays fast, with a note saying so.
// An email opened from History has no raw text (rawText = null): the original isn't kept —
// a note says so, and the tab's Copy / Download buttons are hidden.
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";

const SHOW_LIMIT = 200 * 1024; // about 200 KB of text

export function showRawTab(rawText, totalSize) {
  const isKept = rawText !== null;
  document.querySelectorAll("#panel-raw .tab-action").forEach((button) => { button.hidden = !isKept; });
  if (!isKept) {
    document.getElementById("raw-text").textContent = "";
    showNote("rawNotSaved");
    return;
  }

  const isCut = rawText.length > SHOW_LIMIT;

  const textBox = document.getElementById("raw-text");
  textBox.textContent = isCut ? rawText.slice(0, SHOW_LIMIT) : rawText;
  textBox.scrollTop = 0;

  if (isCut) showNote("rawCut", { shown: formatSize(SHOW_LIMIT), total: formatSize(totalSize) });
  else document.getElementById("raw-note").hidden = true;
}

function showNote(key, values = {}) {
  const note = document.getElementById("raw-note");
  setTranslatedText(note, key, values);
  note.hidden = false;
}
