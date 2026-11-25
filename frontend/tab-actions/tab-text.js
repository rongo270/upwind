// Turns what a result tab shows into plain text — what Copy puts on the clipboard and
// Download saves. Links are always "defanged" (hxxps://evil[.]com) so they can't be clicked
// wherever the text is pasted. The Raw tab is the only exception: it is the original email.
//
// Called by: tab-actions/tab-actions.js
// Uses:      tab-actions/defang.js, result/link-notes.js, result/format-size.js, language/translate.js
import { translate } from "../language/translate.js";
import { noteKey, whereKey } from "../result/link-notes.js";
import { formatSize } from "../result/format-size.js";
import { defangLinksInText, defangUrl } from "./defang.js";

const DIRECTION_MARKS = /[⁦-⁩]/g; // invisible marks used on screen — not wanted in the copy

// tab = "headers" | "content" | "links" | "files" | "raw"
export function textForTab(tab, { email, rawText }) {
  if (tab === "raw") return rawText;
  const text = {
    headers: () => headersText(email.headers),
    content: () => defangLinksInText(email.content.text),
    links: () => linksText(email.links),
    files: () => filesText(email.files),
  }[tab]();
  return text.replace(DIRECTION_MARKS, "");
}

function headersText(headers) {
  const result = (value) => value ?? translate("authNotFound");
  const lines = [
    `SPF: ${result(headers.auth.spf)}   DKIM: ${result(headers.auth.dkim)}   DMARC: ${result(headers.auth.dmarc)}`,
    "",
  ];
  for (const header of headers.all) lines.push(`${header.name}: ${defangLinksInText(header.value)}`);
  return lines.join("\n");
}

function linksText(links) {
  if (!links.length) return translate("noLinks");
  return links.map((link, index) => {
    const lines = [`${index + 1}. ${defangUrl(link.realUrl)}`];
    if (link.url !== link.realUrl) lines.push(`   ${translate("linkWritten")} ${defangUrl(link.url)}`);
    for (const text of link.linkTexts) lines.push(`   ${translate("linkShownAs")} ${defangLinksInText(text)}`);
    if (link.insideOf) lines.push(`   ${translate("linkInsideOf")} ${defangUrl(link.insideOf)}`);
    lines.push(`   ${translate("linkFoundIn")} ${placesText(link.foundIn)}`);
    if (link.notes.length) {
      lines.push(`   ${translate("linkNotes")} ${link.notes.map((note) => translate(noteKey(note))).join(", ")}`);
    }
    return lines.join("\n");
  }).join("\n\n");
}

function placesText(places) {
  return places.map((place) => {
    let text = translate(whereKey(place.where));
    if (place.detail) text += ` (${place.detail})`;
    if (place.inFile) text += " " + translate("linkInFile", { name: place.inFile });
    return text;
  }).join(", ");
}

function filesText(files) {
  if (!files.length) return translate("noFiles");
  return files.map((file, index) => {
    let line = `${index + 1}. ${file.name} — ${file.contentType} — ${formatSize(file.size)}`;
    if (file.inline) line += ` — ${translate("fileInline")}`;
    if (file.isEmail) line += ` — ${translate("fileEmail", { subject: file.emailSubject || "—" })}`;
    return line;
  }).join("\n");
}
