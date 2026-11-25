// Shared by everything that shows a link: the codes the server sends (backend/link_finding/)
// → their texts in language/texts.js, the small coloured "note" badges, and the link's number.
// A link's number is its place in the Links list + 1 — the same in the Links tab, the reader
// view's tags, the hover box and the copied text.
//
// Called by: result/links-tab.js, reader-view/link-hover-box.js, reader-view/link-markers.js,
//            tab-actions/tab-text.js
import { setTranslatedText } from "../language/translate.js";

// Notes that are typical phishing tricks get an orange colour; the rest are grey.
const ALERT_NOTES = new Set([
  "ipAddress", "ipv6", "ipTrick", "otherAlphabet", "disguisedHost", "atSign",
  "hiddenCharacters", "textShowsOtherSite", "javascript", "dataLink", "defanged",
]);

export const NOTE_KEYS = {
  noScheme: "noteNoScheme", ipAddress: "noteIpAddress", ipv6: "noteIpv6", ipTrick: "noteIpTrick",
  otherAlphabet: "noteOtherAlphabet", disguisedHost: "noteDisguisedHost", atSign: "noteAtSign",
  hiddenCharacters: "noteHiddenCharacters", defanged: "noteDefanged", wrapper: "noteWrapper",
  hiddenInside: "noteHiddenInside", textShowsOtherSite: "noteTextShowsOtherSite",
  javascript: "noteJavascript", dataLink: "noteDataLink", email: "noteEmail", phone: "notePhone",
  trackingPixel: "noteTrackingPixel",
};

export const WHERE_KEYS = {
  text: "whereText", htmlLink: "whereHtmlLink", htmlForm: "whereHtmlForm", htmlImage: "whereHtmlImage",
  htmlFrame: "whereHtmlFrame", htmlScript: "whereHtmlScript", htmlRedirect: "whereHtmlRedirect",
  htmlStyle: "whereHtmlStyle", htmlComment: "whereHtmlComment", htmlOther: "whereHtmlOther", header: "whereHeader",
};

export function noteKey(note) {
  return NOTE_KEYS[note] ?? "noteOther";
}

export function whereKey(where) {
  return WHERE_KEYS[where] ?? "whereHtmlOther";
}

// Does this link have a note that is a typical phishing trick? (Later: its risk score decides.)
export function hasWarning(link) {
  return link.notes.some((note) => ALERT_NOTES.has(note));
}

// The small round number of a link: orange when it has a warning, grey when not.
export function makeLinkNumber(index, link) {
  const number = document.createElement("span");
  number.className = "link-number" + (hasWarning(link) ? " is-warning" : "");
  number.textContent = String(index + 1);
  return number;
}

// <div class="link-notes"> with one badge per note
export function makeNoteBadges(notes) {
  const box = document.createElement("div");
  box.className = "link-notes";
  for (const note of notes) {
    const badge = document.createElement("span");
    badge.className = "link-note" + (ALERT_NOTES.has(note) ? " is-alert" : "");
    setTranslatedText(badge, noteKey(note));
    box.append(badge);
  }
  return box;
}
