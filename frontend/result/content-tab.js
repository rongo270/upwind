// The Content tab: the email's message text, as the server found it
// (the plain-text version, or text made from the HTML version), with the phishing wording MARKED.
// The Wording box above it is result/check-box.js.
//
// Called by: result/show-result.js
// Uses:      result/text-marks.js (the marks), result/format-size.js, language/translate.js
import { setTranslatedText } from "../language/translate.js";
import { formatSize } from "./format-size.js";
import { fillWithMarks } from "./text-marks.js";

export function showContentTab(content, wording) {
  const marks = wording?.highlights ?? [];
  fillWithMarks(document.getElementById("content-text"), content.text, marks);   // → text-marks.js
  document.getElementById("content-text").hidden = content.source === "none";
  document.getElementById("content-marks-note").hidden = marks.length === 0;

  // Where the text came from: nothing to say for a normal text version.
  const sourceNote = document.getElementById("content-source-note");
  if (content.source === "html") setTranslatedText(sourceNote, "contentFromHtml");
  if (content.source === "none") setTranslatedText(sourceNote, "contentNone");
  sourceNote.hidden = content.source === "text";

  const cutNote = document.getElementById("content-cut-note");
  if (content.isCut) setTranslatedText(cutNote, "contentCut", { limit: formatSize(content.shownChars) });
  cutNote.hidden = !content.isCut;
}
