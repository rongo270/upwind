// The small number tags right after each link in the reader view, so every link can be spotted
// without hovering. The numbers are the same as in the Links tab. The colour is the link's RISK:
//   grey — low     yellow — medium     orange — high     red — very high     pale "–" — goes nowhere
// The tags get inline "!important" styles: a phishing email's own CSS can't hide or restyle them.
//
// Called by: reader-view/reader-frame.js (addLinkMarkers — once, when the email is shown),
//            reader-view/reader-view.js (setLinkMarkersVisible — the switch, countMarkedLinks — the count)
// Uses:      result/link-risk-display.js (levelOf, isAtLeast)
import { isAtLeast, levelOf } from "../result/link-risk-display.js";

const TAG_STYLE = [
  "all: initial", "display: inline-block", "position: static", "visibility: visible", "opacity: 1",
  "margin: 0 2px", "padding: 0 4px", "border-radius: 6px", "vertical-align: super",
  "font: 700 10px/14px Arial, sans-serif", "cursor: pointer",
].map((rule) => rule + " !important").join("; ");

// [background, text colour] per level
const COLOURS = {
  low: ["#7b8794", "#ffffff"],
  medium: ["#eab308", "#422006"],
  high: ["#ea580c", "#ffffff"],
  veryHigh: ["#dc2626", "#ffffff"],
  nowhere: ["#cbd2d9", "#ffffff"],
};

// page = the document inside the locked frame; links = the Links list
export function addLinkMarkers(page, links) {
  for (const element of page.querySelectorAll("[data-has-link]:not(.md-link-tag)")) {
    const number = element.dataset.link;
    const link = number === undefined ? null : links[Number(number)] ?? null;

    const tag = page.createElement("span");
    tag.className = "md-link-tag";
    tag.dataset.hasLink = "1";                   // hover / click on the tag = on the link
    if (link) tag.dataset.link = number;
    tag.textContent = link ? String(Number(number) + 1) : "–";
    const [background, text] = COLOURS[link ? levelOf(link) : "nowhere"];
    tag.style.cssText = `${TAG_STYLE}; background: ${background} !important; color: ${text} !important`;
    element.after(tag);
  }
}

export function setLinkMarkersVisible(page, visible) {
  for (const tag of page.querySelectorAll(".md-link-tag")) {
    tag.style.setProperty("display", visible ? "inline-block" : "none", "important");
  }
}

// How many different links the message shows, and how many are high / medium risk.
// (Only links — pictures also carry a data-link number, but they are counted in picture-markers.js.)
export function countMarkedLinks(page, links) {
  const numbers = new Set();
  for (const element of page.querySelectorAll("[data-has-link][data-link]:not(.md-link-tag)")) {
    numbers.add(Number(element.dataset.link));
  }
  const shown = [...numbers].map((number) => links[number]).filter(Boolean);
  return {
    count: shown.length,
    high: shown.filter((link) => isAtLeast(levelOf(link), "high")).length,
    medium: shown.filter((link) => levelOf(link) === "medium").length,
  };
}
