// The Raw tab: the email exactly as it is in the file (or as it was pasted).
// Very big emails are cut to the first 200 KB so the page stays fast, with a note saying so.
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";

const SHOW_LIMIT = 200 * 1024; // about 200 KB of text

export function showRawTab(rawText, totalSize) {
  const isCut = rawText.length > SHOW_LIMIT;

  const textBox = document.getElementById("raw-text");
  textBox.textContent = isCut ? rawText.slice(0, SHOW_LIMIT) : rawText;
  textBox.scrollTop = 0;

  const note = document.getElementById("raw-note");
  if (isCut) setTranslatedText(note, "rawCut", { shown: formatSize(SHOW_LIMIT), total: formatSize(totalSize) });
  note.hidden = !isCut;
}
