// Shows the server's SAFE copy of the email (backend/reader_view/) inside a LOCKED frame:
//   1. sandbox="allow-same-origin" on the <iframe> (index.html): no scripts, no forms,
//      no pop-ups, no leaving the frame. "allow-same-origin" WITHOUT "allow-scripts" only lets
//      OUR page look inside the frame (to add the tags and show the box) — the email's code never runs.
//   2. a Content-Security-Policy inside the frame: nothing may load from the internet —
//      only pictures that are inside the email itself (data:).
// Then it adds the number tag after every link (link-markers.js), the 🖼 icons and tracking-pixel
// badges (picture-markers.js), and listens for the mouse, a click / tap, and the keyboard, to show
// the box (link-hover-box.js) — for links AND for pictures (where they would load from).
//
// Called by: reader-view/reader-view.js
// Uses:      reader-view/link-markers.js, reader-view/picture-markers.js, reader-view/link-hover-box.js
import { addLinkMarkers } from "./link-markers.js";
import { addPictureMarkers } from "./picture-markers.js";
import { hideLinkBox, isLinkBoxPinned, moveLinkBox, showLinkBox } from "./link-hover-box.js";

// Everything that shows the box: links (and their tags) and pictures.
const HAS_BOX = "[data-has-link], [data-picture]";

const FRAME_START = `<!DOCTYPE html><html><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src data:">
<style>
  body { margin: 16px; font-family: Arial, Helvetica, sans-serif; font-size: 14px; color: #222; background: #fff; overflow-wrap: anywhere; }
  img { max-width: 100%; height: auto; }
  a[data-has-link] { color: #1a56db; text-decoration: underline; }
  [data-has-link] { cursor: help; }
  [data-has-link]:hover, [data-has-link]:focus { outline: 2px solid #f59e0b; outline-offset: 2px; }
  .md-blocked-image { display: inline-block; box-sizing: border-box; max-width: 100%; min-height: 1px;
    overflow: hidden; vertical-align: middle; border: 1px dashed #9aa5b1; background: #eef2f6;
    color: #52606d; font: 11px Arial, sans-serif; text-align: center; }
  .md-plain-text { white-space: pre-wrap; }
</style></head><body>`;
const FRAME_END = "</body></html>";

// onEscape: Escape pressed inside the frame.  onReady(page): the email is shown and tagged.
export function showInLockedFrame(frame, html, links, { onEscape, onReady }) {
  frame.onload = () => {
    const page = frame.contentDocument;
    if (!page) return;
    addPictureMarkers(page);      // → picture-markers.js
    addLinkMarkers(page, links);  // → link-markers.js
    listenToLinks(page, frame, links, onEscape);
    onReady(page);
  };
  frame.srcdoc = FRAME_START + html + FRAME_END;
}

export function emptyFrame(frame) {
  frame.onload = null;
  frame.srcdoc = "";
}

function listenToLinks(page, frame, links, onEscape) {
  // A click / tap: on a link or its tag → pin its box (nothing is ever opened); elsewhere → hide.
  // preventDefault: nothing in the email may be followed or sent (the frame blocks it too).
  page.addEventListener("click", (event) => {
    event.preventDefault();
    const marked = event.target.closest?.(HAS_BOX);
    if (marked) show(marked, event.clientX, event.clientY, true);
    else hideLinkBox();
  }, true);
  page.addEventListener("submit", (event) => event.preventDefault(), true);

  // The mouse: show the box while over a link (unless a box is pinned).
  page.addEventListener("mouseover", (event) => {
    if (isLinkBoxPinned()) return;
    const marked = event.target.closest?.(HAS_BOX);
    if (marked) show(marked, event.clientX, event.clientY, false);
    else hideLinkBox();
  });
  page.addEventListener("mousemove", (event) => moveLinkBox(frame, event.clientX, event.clientY));
  page.documentElement.addEventListener("mouseleave", () => {
    if (!isLinkBoxPinned()) hideLinkBox();
  });
  page.addEventListener("scroll", hideLinkBox);

  // The keyboard: Tab to a link shows the box under it; Escape closes the window.
  page.addEventListener("focusin", (event) => {
    const marked = event.target.closest?.(HAS_BOX);
    if (!marked) return;
    const area = marked.getBoundingClientRect();
    show(marked, area.left, area.bottom, false);
  });
  page.addEventListener("focusout", () => {
    if (!isLinkBoxPinned()) hideLinkBox();
  });
  page.addEventListener("keydown", (event) => {
    if (event.key === "Escape") onEscape();
  });

  function show(marked, x, y, pin) {
    const number = marked.dataset.link;  // data-link="N" → entry N of the Links list
    const link = number === undefined ? null : links[Number(number)] ?? null;
    const isPicture = marked.dataset.picture === "1";
    showLinkBox(link, Number(number), frame, x, y, pin, isPicture);  // → link-hover-box.js
  }
}
