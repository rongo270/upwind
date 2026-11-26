// Turns what a result tab shows into plain text - what Copy puts on the clipboard and
// Download saves. Links are always "defanged" (hxxps://evil[.]com) so they can't be clicked
// wherever the text is pasted. The Raw tab is the only exception: it is the original email.
//
// Called by: tab-actions/tab-actions.js
// The Links tab gives only the links its filter shows (All / High / Medium / Low).
// The grade card ("verdict") gives the same summary the terminal script prints → verdict-text.js.
// Uses:      tab-actions/defang.js, tab-actions/verdict-text.js, result/risk-display.js, result/links-filter.js,
//            result/format-size.js, language/translate.js
import { translate } from "../language/translate.js";
import { aboutKey, levelKey, levelOf, reasonText, whereKey } from "../result/risk-display.js";
import { isShownByFilter } from "../result/links-filter.js";
import { formatSize } from "../result/format-size.js";
import { defangLinksInText, defangUrl } from "./defang.js";
import { verdictText } from "./verdict-text.js";

const DIRECTION_MARKS = /[⁦-⁩]/g; // invisible marks used on screen - not wanted in the copy

// tab = "verdict" (the grade card) | "headers" | "content" | "links" | "files" | "raw"
export function textForTab(tab, result) {
  const { email, rawText } = result;
  if (tab === "raw") return rawText ?? "";  // null = opened from History: the original isn't kept
  const text = {
    verdict: () => verdictText(result),
    headers: () => headersText(email.headers, email.sender),
    content: () => checkText("wordingTitle", email.wording) + defangLinksInText(email.content.text),
    links: () => linksText(email.links),
    files: () => filesText(email.files),
  }[tab]();
  return text.replace(DIRECTION_MARKS, "");
}

// "Sender: High risk", its reasons, the SPF / DKIM / DMARC results, then every header.
function headersText(headers, sender) {
  const result = (value) => value ?? translate("authNotFound");
  const lines = [`SPF: ${result(headers.auth.spf)}   DKIM: ${result(headers.auth.dkim)}   DMARC: ${result(headers.auth.dmarc)}`, ""];
  for (const header of headers.all) lines.push(`${header.name}: ${defangLinksInText(header.value)}`);
  return checkText("senderTitle", sender) + lines.join("\n");
}

// A check box as text: "Wording: High risk", its reasons, an empty line. Nothing for a missing check.
function checkText(titleKey, check) {
  if (!check) return "";
  const lines = [`${translate(titleKey)}: ${translate(levelKey(check.level))}`];
  for (const reason of check.reasons) {
    const about = aboutKey(reason) ? `${translate(aboutKey(reason))} ` : "";
    lines.push(`   • ${about}${defangLinksInText(translate(...reasonText(reason)))}`);
  }
  return lines.join("\n") + "\n\n";
}

// Only the links the filter shows (result/links-filter.js) - each keeps its own number.
function linksText(links) {
  if (!links.length) return translate("noLinks");
  const shown = links.map((link, index) => [link, index]).filter(([link]) => isShownByFilter(link));
  return shown.map(([link, index]) => {
    // "3. hxxps://paypa1[.]com - High risk", then its reasons, then the details
    const lines = [`${index + 1}. ${defangUrl(link.realUrl)} - ${translate(levelKey(levelOf(link)))}`];
    for (const reason of link.risk?.reasons ?? []) {
      lines.push(`   • ${defangLinksInText(translate(...reasonText(reason)))}`);
    }
    if (link.url !== link.realUrl) lines.push(`   ${translate("linkWritten")} ${defangUrl(link.url)}`);
    for (const text of link.linkTexts) lines.push(`   ${translate("linkShownAs")} ${defangLinksInText(text)}`);
    if (link.insideOf) lines.push(`   ${translate("linkInsideOf")} ${defangUrl(link.insideOf)}`);
    lines.push(`   ${translate("linkFoundIn")} ${placesText(link.foundIn)}`);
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
    let line = `${index + 1}. ${file.name} - ${file.contentType} - ${formatSize(file.size)}`;
    if (file.inline) line += ` - ${translate("fileInline")}`;
    if (file.isEmail) line += ` - ${translate("fileEmail", { subject: file.emailSubject || "-" })}`;
    if (file.risk) line += ` - ${translate(levelKey(file.risk.level))}`;
    for (const reason of file.risk?.reasons ?? []) line += `\n   • ${defangLinksInText(translate(...reasonText(reason)))}`;
    return line;
  }).join("\n");
}
