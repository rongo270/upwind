// The yellow notes above the result tabs: problems the server found while reading the email
// (it still shows the email). The codes come from backend/email_parsing/parse_warnings.py.
import { setTranslatedText } from "../language/translate.js";

const TEXT_KEY_FOR_CODE = {
  noHeaders: "warnNoHeaders",
  tooManyParts: "warnTooManyParts",
  tooDeep: "warnTooDeep",
  tooManyHeaders: "warnTooManyHeaders",
  badCharset: "warnBadCharset",
  brokenStructure: "warnBrokenStructure",
  tooManyLinks: "warnTooManyLinks",
};

export function showWarnings(warnings) {
  const list = document.getElementById("result-warnings");
  list.replaceChildren();

  for (const warning of warnings) {
    const item = document.createElement("li");
    const sentence = document.createElement("span");
    setTranslatedText(sentence, TEXT_KEY_FOR_CODE[warning.code] ?? "warnUnknown");
    item.append(sentence);

    if (warning.detail) {
      const detail = document.createElement("span");
      detail.className = "warning-detail";
      detail.textContent = warning.detail; // technical names, shown as they are
      item.append(detail);
    }
    list.append(item);
  }
  list.hidden = warnings.length === 0;
}

export function hideWarnings() {
  document.getElementById("result-warnings").hidden = true;
}
