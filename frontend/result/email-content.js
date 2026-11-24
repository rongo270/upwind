// The box that shows the email's raw text, exactly as it is.
// Very big emails are cut to the first 200 KB so the page stays fast, with a note saying so.
// (Only the display is cut — the whole file is kept for the real scan later.)
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";

const SHOW_LIMIT = 200 * 1024; // about 200 KB of text

export function showEmailContent(text, totalSize) {
  const isCut = text.length > SHOW_LIMIT;

  const textBox = document.getElementById("email-content-text");
  textBox.textContent = isCut ? text.slice(0, SHOW_LIMIT) : text;
  textBox.scrollTop = 0;

  const note = document.getElementById("email-content-note");
  if (isCut) {
    setTranslatedText(note, "contentCut", { shown: formatSize(SHOW_LIMIT), total: formatSize(totalSize) });
  }
  note.hidden = !isCut;

  document.getElementById("email-content").hidden = false;
}

export function hideEmailContent() {
  document.getElementById("email-content").hidden = true;
  document.getElementById("email-content-text").textContent = "";
}
