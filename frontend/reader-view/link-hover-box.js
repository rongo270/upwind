// The small box that shows where a link really goes, in the reader view:
// the link's number (same as in the Links tab), the website, its RISK level, the full address,
// and the reasons for the risk.
//   hover a link  → the box follows the mouse
//   click / tap   → the box is "pinned": it stays (needed on phones) until a click elsewhere,
//                   and gets the Copy safe / Copy exact buttons (the link is never opened)
// The box lives in OUR page (index.html: #link-hover-box), on top of the locked frame.
//
// Called by: reader-view/reader-frame.js, reader-view/reader-view.js (hideLinkBox)
// Uses:      result/link-risk-display.js (number, risk badge, reasons), result/link-copy-buttons.js,
//            language/translate.js
import { setTranslatedText } from "../language/translate.js";
import { makeLinkNumber, makeReasonList, makeRiskBadge } from "../result/link-risk-display.js";
import { makeLinkCopyButtons } from "../result/link-copy-buttons.js";

const GAP = 14;
let pinned = false;

// link = one entry of the Links list (index = its place in the list), or null when it goes nowhere.
// isPicture: a blocked picture → "Loads from:" instead of "Really goes to:".
export function showLinkBox(link, index, frame, x, y, pin = false, isPicture = false) {
  const box = document.getElementById("link-hover-box");
  fillBox(box, link, index, isPicture);
  if (pin && link) box.append(makeLinkCopyButtons(link));  // → result/link-copy-buttons.js
  box.classList.toggle("is-pinned", pin);                   // a pinned box can be clicked
  box.hidden = false;
  pinned = pin;
  placeBox(box, frame, x, y);
}

export function moveLinkBox(frame, x, y) {
  const box = document.getElementById("link-hover-box");
  if (!box.hidden && !pinned) placeBox(box, frame, x, y);
}

export function hideLinkBox() {
  const box = document.getElementById("link-hover-box");
  box.hidden = true;
  box.classList.remove("is-pinned");
  pinned = false;
}

export function isLinkBoxPinned() {
  return pinned;
}

function fillBox(box, link, index, isPicture) {
  box.replaceChildren();
  if (!link) {
    box.append(makeText("div", "hover-box-note", "hoverNoAddress"));
    return;
  }

  const site = document.createElement("div");
  site.className = "hover-box-site";
  site.append(makeLinkNumber(index, link), " ", isolated(link.host || `${link.scheme}:`), " ", makeRiskBadge(link));
  box.append(site);

  const goesTo = document.createElement("div");
  goesTo.className = "hover-box-row";
  const label = isPicture ? "pictureLoadsFrom" : "linkGoesTo";
  goesTo.append(makeText("span", "hover-box-label", label), " ", isolated(link.realUrl, "hover-box-address"));
  box.append(goesTo);

  if (link.insideOf) {
    const inside = document.createElement("div");
    inside.className = "hover-box-row";
    inside.append(makeText("span", "hover-box-label", "linkInsideOf"), " ", isolated(link.insideOf, "hover-box-address"));
    box.append(inside);
  }
  if (link.risk?.reasons?.length) box.append(makeReasonList(link));  // → result/link-risk-display.js
}

// x, y = mouse position inside the frame → turned into a position on our page, kept on screen.
function placeBox(box, frame, x, y) {
  const frameArea = frame.getBoundingClientRect();
  let left = frameArea.left + x + GAP;
  let top = frameArea.top + y + GAP;
  if (left + box.offsetWidth > window.innerWidth - 8) left = window.innerWidth - box.offsetWidth - 8;
  if (top + box.offsetHeight > window.innerHeight - 8) top = frameArea.top + y - box.offsetHeight - GAP;
  box.style.left = `${Math.max(8, left)}px`;
  box.style.top = `${Math.max(8, top)}px`;
}

function makeText(tag, className, key) {
  const element = document.createElement(tag);
  element.className = className;
  setTranslatedText(element, key);
  return element;
}

function isolated(text, className) {
  const element = document.createElement("bdi");
  if (className) element.className = className;
  element.textContent = text;
  return element;
}
