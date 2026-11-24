// The Links tab: every link the server found in the email — the website it really goes to,
// how it was written, where in the email it was found, and notes about how it is written.
// Links are shown as plain text only (textContent) — never clickable.
//
// Called by: result/show-result.js (showLinksTab), after scan/scan-button.js got the server's
//            reply through api/parse-email.js (POST /api/parse).
// The links: made by backend/link_finding/link_list.py.  Texts: language/texts.js.
import { setTranslatedText } from "../language/translate.js";

// Notes that are typical phishing tricks get an orange colour; the rest are grey.
const ALERT_NOTES = new Set([
  "ipAddress", "ipv6", "ipTrick", "otherAlphabet", "disguisedHost", "atSign",
  "hiddenCharacters", "textShowsOtherSite", "javascript", "dataLink", "defanged",
]);

// Codes from the server (backend/link_finding/) → texts in language/texts.js
const NOTE_KEYS = {
  noScheme: "noteNoScheme", ipAddress: "noteIpAddress", ipv6: "noteIpv6", ipTrick: "noteIpTrick",
  otherAlphabet: "noteOtherAlphabet", disguisedHost: "noteDisguisedHost", atSign: "noteAtSign",
  hiddenCharacters: "noteHiddenCharacters", defanged: "noteDefanged", wrapper: "noteWrapper",
  hiddenInside: "noteHiddenInside", textShowsOtherSite: "noteTextShowsOtherSite",
  javascript: "noteJavascript", dataLink: "noteDataLink", email: "noteEmail", phone: "notePhone",
};
const WHERE_KEYS = {
  text: "whereText", htmlLink: "whereHtmlLink", htmlForm: "whereHtmlForm", htmlImage: "whereHtmlImage",
  htmlFrame: "whereHtmlFrame", htmlScript: "whereHtmlScript", htmlRedirect: "whereHtmlRedirect",
  htmlStyle: "whereHtmlStyle", htmlComment: "whereHtmlComment", htmlOther: "whereHtmlOther", header: "whereHeader",
};

export function showLinksTab(links) {
  document.getElementById("links-count").textContent = links.length;
  document.getElementById("links-empty").hidden = links.length > 0;
  document.getElementById("links-list").replaceChildren(...links.map(makeLinkItem));
}

function makeLinkItem(link) {
  const item = make("li", "link-item");

  // Title: the website — or the kind of link when there is no website (javascript:, tel:, …)
  const title = make("div", "link-host");
  title.append(isolated(link.host || `${link.scheme}:`));
  if (link.hostAscii && link.hostAscii !== link.host) {
    const ascii = make("span", "link-host-ascii");
    ascii.append(isolated(link.hostAscii));
    title.append(" ", ascii);
  }
  item.append(title);

  item.append(makeRow("linkWritten", link.url));
  if (link.realUrl !== link.url) item.append(makeRow("linkGoesTo", link.realUrl));
  for (const text of link.linkTexts) item.append(makeRow("linkShownAs", text, false));
  if (link.insideOf) item.append(makeRow("linkInsideOf", link.insideOf));
  item.append(makeFoundInRow(link.foundIn));
  if (link.notes.length) item.append(makeNotes(link.notes));
  return item;
}

// "Label: value" — the value is put in as plain text, never HTML.
function makeRow(labelKey, value, isAddress = true) {
  const row = make("div", "link-row");
  const label = make("span", "link-label");
  setTranslatedText(label, labelKey);
  const shown = isolated(value);
  if (isAddress) shown.className = "link-address";
  row.append(label, " ", shown);
  return row;
}

// "Found in: HTML link or button, header (List-Unsubscribe), message text in file invoice.html"
function makeFoundInRow(places) {
  const row = make("div", "link-row");
  const label = make("span", "link-label");
  setTranslatedText(label, "linkFoundIn");
  row.append(label, " ");

  places.forEach((place, index) => {
    if (index > 0) row.append(", ");
    const where = make("span");
    setTranslatedText(where, WHERE_KEYS[place.where] ?? "whereHtmlOther");
    row.append(where);
    if (place.detail) row.append(" (", isolated(place.detail), ")");
    if (place.inFile) {
      const inFile = make("span");
      setTranslatedText(inFile, "linkInFile", { name: place.inFile });
      row.append(" ", inFile);
    }
  });
  return row;
}

function makeNotes(notes) {
  const box = make("div", "link-notes");
  for (const note of notes) {
    const badge = make("span", "link-note" + (ALERT_NOTES.has(note) ? " is-alert" : ""));
    setTranslatedText(badge, NOTE_KEYS[note] ?? "noteOther");
    box.append(badge);
  }
  return box;
}

function make(tag, className) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  return element;
}

// <bdi> keeps an address readable on the Hebrew page (and Hebrew addresses on the English page).
function isolated(text) {
  const element = document.createElement("bdi");
  element.textContent = text;
  return element;
}
