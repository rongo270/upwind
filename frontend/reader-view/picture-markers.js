// Pictures in the reader view (none of them is ever loaded from the internet):
//   - a normal internet picture → its grey box gets a 🖼 icon
//   - a TRACKING PIXEL (invisible picture that tells the sender the email was opened)
//     → a small visible "👁 tracking pixel" badge where it hides
// Hovering or clicking either one shows where it would load from (link-hover-box.js).
// The badges use inline "!important" styles: the email's own CSS can't hide or restyle them.
//
// Called by: reader-view/reader-frame.js (addPictureMarkers - once, when the email is shown),
//            reader-view/reader-view.js (setPictureMarkersVisible - the switch, countTrackingPixels)
// Uses:      language/translate.js
import { translate } from "../language/translate.js";

const PIXEL_BADGE_STYLE = [
  "all: initial", "display: inline-block", "position: static", "visibility: visible", "opacity: 1",
  "margin: 0 2px", "padding: 1px 6px", "border-radius: 6px", "border: 1px solid #f59e0b",
  "background: #fef3c7", "color: #92400e", "font: 700 11px/16px Arial, sans-serif", "cursor: pointer",
].map((rule) => rule + " !important").join("; ");

// page = the document inside the locked frame
export function addPictureMarkers(page) {
  for (const box of page.querySelectorAll(".md-blocked-image")) {
    box.textContent = "🖼";
    box.setAttribute("aria-label", translate("readerImageBlocked"));
  }
  for (const pixel of page.querySelectorAll(".md-tracking-pixel")) {
    pixel.textContent = `👁 ${translate("readerTrackingPixel")}`;
    pixel.style.cssText = PIXEL_BADGE_STYLE;
  }
}

// The "Show link markers" switch: off = the pixel is invisible again, as the reader sees it.
export function setPictureMarkersVisible(page, visible) {
  for (const pixel of page.querySelectorAll(".md-tracking-pixel")) {
    pixel.style.setProperty("display", visible ? "inline-block" : "none", "important");
  }
}

export function countTrackingPixels(page) {
  return page.querySelectorAll(".md-tracking-pixel").length;
}
