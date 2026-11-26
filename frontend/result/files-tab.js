// The Files tab: the email's attachments - name, type, size, and each file's RISK with its reasons
// (from backend/file_risk/: the name, the real type, what is inside). Files are only listed,
// never opened or downloaded. The number of files also shows on the tab itself.
//
// Called by: result/show-result.js
// Uses:      result/risk-display.js (the same badge and reasons as links), result/format-size.js
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";
import { makeReasonList, makeRiskBadge } from "./risk-display.js";

export function showFilesTab(files) {
  document.getElementById("files-count").textContent = files.length;
  document.getElementById("files-empty").hidden = files.length > 0;

  const list = document.getElementById("files-list");
  list.replaceChildren(...files.map(makeFileItem));
}

function makeFileItem(file) {
  const item = document.createElement("li");
  item.className = "file-item";

  const icon = document.createElement("span");
  icon.className = "file-icon";
  icon.textContent = file.isEmail ? "✉️" : "📎";

  // Shown as plain text, never as HTML. <bdi> keeps a Hebrew name readable on the English page.
  const name = document.createElement("div");
  name.className = "file-name";
  const isolated = document.createElement("bdi");
  isolated.textContent = file.name;
  name.append(isolated);
  if (file.risk) name.append(" ", makeRiskBadge(file));      // → risk-display.js

  const details = document.createElement("div");
  details.className = "file-details";
  details.textContent = `${file.contentType} · ${formatSize(file.size)}`;

  const info = document.createElement("div");
  info.append(name, details);

  if (file.inline) info.append(makeNote("fileInline"));
  if (file.isEmail) info.append(makeNote("fileEmail", { subject: file.emailSubject || "-" }));
  if (file.risk?.reasons.length) info.append(makeReasonList(file));   // → risk-display.js

  item.append(icon, info);
  return item;
}

function makeNote(key, values) {
  const note = document.createElement("div");
  note.className = "file-note";
  setTranslatedText(note, key, values);
  return note;
}
