// The small number tags right after each link in the reader view, so every link can be spotted
// without hovering. The numbers are the same as in the Links tab. Colours:
//   orange — the link has a warning     grey — no warning     light grey "–" — goes nowhere
// The tags get inline "!important" styles: a phishing email's own CSS can't hide or restyle them.
//
// Called by: reader-view/reader-frame.js (addLinkMarkers — once, when the email is shown),
//            reader-view/reader-view.js (setLinkMarkersVisible — the switch, countMarkedLinks — the count)
// Uses:      result/link-notes.js (hasWarning)
import { hasWarning } from "../result/link-notes.js";

const TAG_STYLE = [
  "all: initial", "display: inline-block", "position: static", "visibility: visible", "opacity: 1",
  "margin: 0 2px", "padding: 0 4px", "border-radius: 6px", "vertical-align: super",
  "font: 700 10px/14px Arial, sans-serif", "color: #ffffff", "cursor: pointer",
].map((rule) => rule + " !important").join("; ");
const COLOURS = { warning: "#ea580c", normal: "#7b8794", nowhere: "#cbd2d9" };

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
    const colour = !link ? COLOURS.nowhere : hasWarning(link) ? COLOURS.warning : COLOURS.normal;
    tag.style.cssText = `${TAG_STYLE}; background: ${colour} !important`;
    element.after(tag);
  }
}

export function setLinkMarkersVisible(page, visible) {
  for (const tag of page.querySelectorAll(".md-link-tag")) {
    tag.style.setProperty("display", visible ? "inline-block" : "none", "important");
  }
}

// How many different links the message shows, and how many of them have a warning.
// (Only links — pictures also carry a data-link number, but they are counted in picture-markers.js.)
export function countMarkedLinks(page, links) {
  const numbers = new Set();
  for (const element of page.querySelectorAll("[data-has-link][data-link]:not(.md-link-tag)")) {
    numbers.add(Number(element.dataset.link));
  }
  const shown = [...numbers].map((number) => links[number]).filter(Boolean);
  return { count: shown.length, warnings: shown.filter(hasWarning).length };
}
