// The Scan button: takes the email from the input area, sends it to the server
// to be split and graded, and shows the result. The server also saves it to the History -
// a small note under the result says whether it was saved (history/saved-note.js).
import { getEmailInput } from "../email-input/get-email-input.js";
import { parseEmailOnServer } from "../api/parse-email.js";
import { showFileResult, showPastedResult, showError } from "../result/show-result.js";
import { setTranslatedText } from "../language/translate.js";
import { switchToResultMode } from "./scan-mode.js";
import { hideSavedNote, showSavedNote } from "../history/saved-note.js";

export function setupScanButton() {
  document.getElementById("scan-button").addEventListener("click", scan);
}

async function scan() {
  const input = await getEmailInput();
  if (input.errorKey) {
    showError(input.errorKey);
    return;
  }

  hideSavedNote();
  setScanning(true);
  const reply = await parseEmailOnServer(input.kind === "file" ? input.file : input.text);
  setScanning(false);

  if (reply.errorKey) {
    showError(reply.errorKey, reply.values); // the input stays, so the user can fix it
    return;
  }

  if (input.kind === "file") {
    showFileResult(input.file, input.text, reply.email);
  } else {
    showPastedResult(input.text, reply.email);
  }
  showSavedNote(reply.email.savedId);  // → history/saved-note.js
  switchToResultMode();
}

// While waiting for the server: "Scanning…" and the button can't be clicked again.
function setScanning(isScanning) {
  const button = document.getElementById("scan-button");
  button.disabled = isScanning;
  setTranslatedText(button, isScanning ? "scanning" : "scan");
}
