// The Content tab: the email's message text, as the server found it
// (the plain-text version, or text made from the HTML version).
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";

export function showContentTab(content) {
  document.getElementById("content-text").textContent = content.text;
  document.getElementById("content-text").hidden = content.source === "none";

  // Where the text came from: nothing to say for a normal text version.
  const sourceNote = document.getElementById("content-source-note");
  if (content.source === "html") setTranslatedText(sourceNote, "contentFromHtml");
  if (content.source === "none") setTranslatedText(sourceNote, "contentNone");
  sourceNote.hidden = content.source === "text";

  const cutNote = document.getElementById("content-cut-note");
  if (content.isCut) setTranslatedText(cutNote, "contentCut", { limit: formatSize(content.shownChars) });
  cutNote.hidden = !content.isCut;
}
