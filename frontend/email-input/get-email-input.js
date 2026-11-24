// Collects what the user gave us, depending on the open tab:
//   { kind: "file", file, text }  — a file from the Upload tab, and the text inside it
//   { kind: "text", text }        — text from the Paste tab
//   { errorKey }                  — nothing usable (the key is a text in language/texts.js)
import { getActiveTab } from "../tabs/tabs.js";
import { getChosenFile } from "./file-picker.js";
import { getPastedText } from "./paste-box.js";
import { readEmailFile } from "./read-email-file.js";

export async function getEmailInput() {
  if (getActiveTab("input-tabs") === "upload") {
    const file = getChosenFile();
    if (!file) return { errorKey: "errorNoFile" };

    try {
      return { kind: "file", file, text: await readEmailFile(file) };
    } catch {
      // e.g. the file was moved or deleted after it was chosen
      return { errorKey: "errorReadFile" };
    }
  }

  const text = getPastedText();
  return text.trim() ? { kind: "text", text } : { errorKey: "errorEmptyPaste" };
}
