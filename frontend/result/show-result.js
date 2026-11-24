// The result under the Scan button: one info line (or an error),
// and for an email, its text in the box below it (see email-content.js).
import { setTranslatedText } from "../language/translate.js";
import { showEmailContent, hideEmailContent } from "./email-content.js";
import { formatSize } from "./format-size.js";

// "File: invoice.eml · 12 KB" + the file's text.
export function showFileResult(file, text) {
  showLine("resultFile", { name: file.name, size: formatSize(file.size) }, false);
  showEmailContent(text, file.size);
}

// "Pasted email (1,240 characters)" + the pasted text.
export function showPastedResult(text) {
  showLine("resultPasted", { count: text.length.toLocaleString("en-US") }, false);
  showEmailContent(text, text.length);
}

// A red error line, and no email text.
export function showError(key) {
  showLine(key, {}, true);
  hideEmailContent();
}

function showLine(key, values, isError) {
  const line = document.getElementById("result-line");
  setTranslatedText(line, key, values);
  line.classList.toggle("is-error", isError);
  document.getElementById("result").hidden = false;
}
