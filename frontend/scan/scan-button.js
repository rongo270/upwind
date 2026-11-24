// The Scan button: takes the email from the input area and shows the result.
// For now the "result" is the email itself (info line + its text) —
// the real phishing check will be added here later.
import { getEmailInput } from "../email-input/get-email-input.js";
import { showFileResult, showPastedResult, showError } from "../result/show-result.js";

export function setupScanButton() {
  document.getElementById("scan-button").addEventListener("click", scan);
}

async function scan() {
  const input = await getEmailInput();

  if (input.errorKey) {
    showError(input.errorKey);
  } else if (input.kind === "file") {
    showFileResult(input.file, input.text);
  } else {
    showPastedResult(input.text);
  }
}
