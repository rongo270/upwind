// The grade card as plain text — what Copy / Download on the card give. The same summary the terminal
// script prints (backend/cli/summary_text.py), in the page's language; every link defanged.
//
//   Mail Detector — invoice.eml
//
//   VERY HIGH RISK · 94/100 — Phishing — dangerous: don't click, don't reply, don't open its files
//   Why: it pushes you to act and gives you a risky link
//
//     Sender     High risk        The name says PayPal, but the address … isn't PayPal's
//     Wording    Medium risk      Asks you to log in or confirm your details: "verify your account"
//     Links      High risk        1 of 3 links have warning signs
//     Files      —                nothing to check
//
//   The strongest signs:
//     1. [Sender] The name says PayPal, but …
//   Not checked:
//     - …
//
// Called by: tab-actions/tab-text.js (the "verdict" tab)
// Uses:      result/verdict-display.js (which text key), result/risk-display.js, language/translate.js, defang.js
import { translate } from "../language/translate.js";
import { aboutKey, levelKey, reasonText } from "../result/risk-display.js";
import { AREAS, areaTitleKey, headlineKey, notCheckedKey, noteKey, signPlace, storyKey } from "../result/verdict-display.js";
import { defangLinksInText } from "./defang.js";

const COUNT_KEYS = { links: "verdictLinksCount", files: "verdictFilesCount" };
const LABEL_WIDTH = 11;
const LEVEL_WIDTH = 17;

export function verdictText({ email, rawText, file, savedFileName }) {
  const verdict = email.verdict;
  const name = file?.name ?? savedFileName ?? (rawText !== null
    ? translate("resultPasted", { count: rawText.length.toLocaleString("en-US") })
    : translate("historyPasted"));  // a pasted email opened from History
  const lines = [translate("cliTitle", { app: translate("appName"), file: name }), ""];

  lines.push(`${translate(levelKey(verdict.level)).toUpperCase()} · ${translate("verdictScore", { score: verdict.score })}`
             + ` — ${translate(headlineKey(verdict.level))}`);
  if (verdict.stories.length) {
    lines.push(`${translate("verdictWhy")} ${verdict.stories.map((story) => translate(storyKey(story))).join("; ")}`);
  }
  for (const note of verdict.notes) lines.push(translate(noteKey(note), note.values));

  lines.push("");
  for (const area of AREAS) {
    const part = verdict.areas[area];
    const level = part.level === "none" ? "—" : translate(levelKey(part.level));
    lines.push(`  ${translate(areaTitleKey(area)).padEnd(LABEL_WIDTH)}${level.padEnd(LEVEL_WIDTH)}${areaDetail(area, part, verdict)}`);
  }

  if (verdict.topReasons.length) {
    lines.push("", translate("verdictTopReasons"));
    verdict.topReasons.forEach((sign, index) => lines.push(`  ${index + 1}. [${placeText(sign)}] ${signText(sign)}`));
    if (verdict.moreReasons) lines.push(`  ${translate("verdictMore", { count: verdict.moreReasons })}`);
  }
  if (verdict.notChecked.length) {
    lines.push("", translate("verdictNotChecked"));
    for (const item of verdict.notChecked) lines.push(`  - ${translate(notCheckedKey(item), item.values)}`);
  }
  return defangLinksInText(lines.join("\n"));
}

// A part's line: "1 of 3 links have warning signs" · its strongest sign · "no warning signs" · "nothing to check"
function areaDetail(area, part, verdict) {
  if (part.level === "none") return translate("verdictAreaNone");
  if (COUNT_KEYS[area]) return translate(COUNT_KEYS[area], { risky: part.risky, count: part.count });
  const first = verdict.topReasons.find((sign) => sign.area === area);
  return first ? signText(first) : translate("verdictAreaClean");
}

function placeText(sign) {
  return signPlace(sign).map((piece) => (piece.key ? translate(piece.key, piece.values) : piece.text)).join(" · ");
}

function signText(sign) {
  const about = aboutKey(sign) ? `${translate(aboutKey(sign))} ` : "";
  return about + translate(...reasonText(sign));
}
