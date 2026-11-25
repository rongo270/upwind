// The Links tab: every link the server found in the email — the website it really goes to,
// how it was written, where in the email it was found, and notes about how it is written.
// Links are shown as plain text only (textContent) — never clickable.
//
// Called by: result/show-result.js (showLinksTab), after scan/scan-button.js got the server's
//            reply through api/parse-email.js (POST /api/parse).
// The links: made by backend/link_finding/link_list.py.  Texts: language/texts.js.
// Uses: result/link-notes.js — the note badges and the "found in" texts (shared with the reader view),
//       result/link-copy-buttons.js — Copy safe / Copy exact on every link.
import { setTranslatedText } from "../language/translate.js";
import { makeLinkNumber, makeNoteBadges, whereKey } from "./link-notes.js";
import { makeLinkCopyButtons } from "./link-copy-buttons.js";

export function showLinksTab(links) {
  document.getElementById("links-count").textContent = links.length;
  document.getElementById("links-empty").hidden = links.length > 0;
  document.getElementById("links-list").replaceChildren(...links.map(makeLinkItem));
}

function makeLinkItem(link, index) {
  const item = make("li", "link-item");

  // Title: the link's number (same as the reader view's tags) + the website —
  // or the kind of link when there is no website (javascript:, tel:, …)
  const title = make("div", "link-host");
  title.append(makeLinkNumber(index, link), " ", isolated(link.host || `${link.scheme}:`));
  if (link.hostAscii && link.hostAscii !== link.host) {
    const ascii = make("span", "link-host-ascii");
    ascii.append(isolated(link.hostAscii));
    title.append(" ", ascii);
  }
  title.append(makeLinkCopyButtons(link));  // → link-copy-buttons.js (Copy safe / Copy exact)
  item.append(title);

  item.append(makeRow("linkWritten", link.url));
  if (link.realUrl !== link.url) item.append(makeRow("linkGoesTo", link.realUrl));
  for (const text of link.linkTexts) item.append(makeRow("linkShownAs", text, false));
  if (link.insideOf) item.append(makeRow("linkInsideOf", link.insideOf));
  item.append(makeFoundInRow(link.foundIn));
  if (link.notes.length) item.append(makeNoteBadges(link.notes));  // → link-notes.js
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
    setTranslatedText(where, whereKey(place.where));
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
