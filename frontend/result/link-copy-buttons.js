// Two small buttons that copy ONE link - nothing is ever opened:
//   "Copy safe"  → hxxps://evil[.]com/login   defanged: can't become a clickable link where you paste it
//   "Copy exact" → https://evil.com/login     the real address, e.g. to check it on VirusTotal
// What is copied is where the link REALLY goes (realUrl - read like a browser by the server).
// "Copy exact" on a High-risk link is written to the activity log (activity/report-risky-copy.js).
//
// Called by: result/links-tab.js (every link), reader-view/link-hover-box.js (the box, after a click)
// Uses:      tab-actions/copy-to-clipboard.js, tab-actions/defang.js, tab-actions/button-feedback.js,
//            activity/report-risky-copy.js
import { setTranslatedText } from "../language/translate.js";
import { copyToClipboard } from "../tab-actions/copy-to-clipboard.js";
import { defangUrl } from "../tab-actions/defang.js";
import { showButtonDone } from "../tab-actions/button-feedback.js";
import { reportIfRiskyCopy } from "../activity/report-risky-copy.js";

export function makeLinkCopyButtons(link) {
  const buttons = document.createElement("span");
  buttons.className = "link-copy-buttons";
  buttons.append(
    makeButton("copySafe", () => defangUrl(link.realUrl)),  // → tab-actions/defang.js
    makeButton("copyExact", () => link.realUrl, () => reportIfRiskyCopy(link)),  // → activity/report-risky-copy.js
  );
  return buttons;
}

function makeButton(labelKey, textToCopy, afterCopy = () => {}) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "link-copy-button";

  const icon = document.createElement("span");
  icon.setAttribute("aria-hidden", "true");
  icon.textContent = "⧉";
  const label = document.createElement("span");
  setTranslatedText(label, labelKey);
  button.append(icon, " ", label);

  button.addEventListener("click", async (event) => {
    event.stopPropagation();  // the click only copies - it doesn't close or move anything
    const copied = await copyToClipboard(textToCopy());  // → tab-actions/copy-to-clipboard.js
    showButtonDone(button, copied ? "copied" : "copyFailed");
    if (copied) afterCopy();
  });
  return button;
}
