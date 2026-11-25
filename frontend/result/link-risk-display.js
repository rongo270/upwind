// Shared by everything that shows a link: its number, its RISK (level badge + colour), the reasons
// for it, and the "found in" texts. The risk comes from the server (backend/link_risk/):
//   link.risk = { level: "low" | "medium" | "high" | "veryHigh", reasons: [{ code, strength, values }] }
// A link's number is its place in the Links list + 1 — the same in the Links tab, the reader view's
// tags, the hover box and the copied text.
//
// Called by: result/links-tab.js, reader-view/link-hover-box.js, reader-view/link-markers.js,
//            tab-actions/tab-text.js
import { setTranslatedText } from "../language/translate.js";

const LEVEL_KEYS = { low: "riskLow", medium: "riskMedium", high: "riskHigh", veryHigh: "riskVeryHigh" };

const WHERE_KEYS = {
  text: "whereText", htmlLink: "whereHtmlLink", htmlForm: "whereHtmlForm", htmlImage: "whereHtmlImage",
  htmlFrame: "whereHtmlFrame", htmlScript: "whereHtmlScript", htmlRedirect: "whereHtmlRedirect",
  htmlStyle: "whereHtmlStyle", htmlComment: "whereHtmlComment", htmlOther: "whereHtmlOther", header: "whereHeader",
};

export function levelOf(link) {
  return link.risk?.level ?? "low";
}

export function isAtLeast(level, than) {
  const order = ["low", "medium", "high", "veryHigh"];
  return order.indexOf(level) >= order.indexOf(than);
}

export function levelKey(level) {
  return LEVEL_KEYS[level] ?? "riskLow";
}

export function whereKey(where) {
  return WHERE_KEYS[where] ?? "whereHtmlOther";
}

// A reason's text in language/texts.js: "brandLookAlike" → "reasonBrandLookAlike".
// "Hides a risky link" has one text per level ("…which is high risk").
export function reasonText(reason) {
  if (reason.code === "hidesRiskyLink") return [`reasonHidesRiskyLink${capital(reason.values.level)}`, reason.values];
  return [`reason${capital(reason.code)}`, reason.values];
}

// The link's round number, coloured by its level.
export function makeLinkNumber(index, link) {
  const number = document.createElement("span");
  number.className = `link-number level-${levelOf(link)}`;
  number.textContent = String(index + 1);
  return number;
}

// "High risk" — a small coloured badge.
export function makeRiskBadge(link) {
  const badge = document.createElement("span");
  badge.className = `risk-badge level-${levelOf(link)}`;
  setTranslatedText(badge, levelKey(levelOf(link)));
  return badge;
}

// The reasons, strongest first, each with a coloured dot (strong / medium / weak).
export function makeReasonList(link) {
  const list = document.createElement("ul");
  list.className = "risk-reasons";
  for (const reason of link.risk?.reasons ?? []) {
    const item = document.createElement("li");
    item.className = `strength-${reason.strength}`;
    const dot = document.createElement("span");
    dot.className = "reason-dot";
    dot.setAttribute("aria-hidden", "true");
    const text = document.createElement("span");
    const [key, values] = reasonText(reason);
    setTranslatedText(text, key, values);
    item.append(dot, text);
    list.append(item);
  }
  return list;
}

function capital(text) {
  return text ? text[0].toUpperCase() + text.slice(1) : "";
}
