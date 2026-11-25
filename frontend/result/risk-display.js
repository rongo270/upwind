// Shows a RISK — the level badge + colour and the reasons — for a link or for the sender.
// Both come from the server in the same shape:
//   link.risk (backend/link_risk/)  and  email.sender (backend/sender_risk/)
//   = { level: "low" | "medium" | "high" | "veryHigh", reasons: [{ code, strength, values }] }
// A reason can say what it is about: "about": "senderDomain" → "Sender's domain: looks like PayPal …"
// (the sender's domain is judged with the link checks' rules and texts).
// For links also: the link's number and the "found in" texts. A link's number is its place in the
// Links list + 1 — the same in the Links tab, the reader view's tags, the hover box and the copied text.
//
// Called by: result/links-tab.js, result/links-filter.js, result/check-box.js, result/files-tab.js,
//            reader-view/link-hover-box.js, reader-view/link-markers.js, tab-actions/tab-text.js
import { setTranslatedText } from "../language/translate.js";

const LEVEL_KEYS = { low: "riskLow", medium: "riskMedium", high: "riskHigh", veryHigh: "riskVeryHigh" };

const WHERE_KEYS = {
  text: "whereText", htmlLink: "whereHtmlLink", htmlForm: "whereHtmlForm", htmlImage: "whereHtmlImage",
  htmlFrame: "whereHtmlFrame", htmlScript: "whereHtmlScript", htmlRedirect: "whereHtmlRedirect",
  htmlStyle: "whereHtmlStyle", htmlComment: "whereHtmlComment", htmlOther: "whereHtmlOther", header: "whereHeader",
  fileLink: "whereFileLink",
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
  return makeLevelBadge(levelOf(link));
}

export function makeLevelBadge(level) {
  const badge = document.createElement("span");
  badge.className = `risk-badge level-${level}`;
  setTranslatedText(badge, levelKey(level));
  return badge;
}

// The reasons, strongest first, each with a coloured dot (strong / medium / weak).
export function makeReasonList(link) {
  return makeReasonItems(link.risk?.reasons ?? []);
}

export function makeReasonItems(reasons) {
  const list = document.createElement("ul");
  list.className = "risk-reasons";
  for (const reason of reasons) {
    const item = document.createElement("li");
    item.className = `strength-${reason.strength}`;
    const dot = document.createElement("span");
    dot.className = "reason-dot";
    dot.setAttribute("aria-hidden", "true");
    const text = document.createElement("span");
    const [key, values] = reasonText(reason);
    setTranslatedText(text, key, values);
    // The label and the text are SIBLINGS: switching language rewrites each one by itself.
    const words = document.createElement("span");
    const about = aboutKey(reason);
    if (about) {
      const label = document.createElement("span");
      label.className = "reason-about";
      setTranslatedText(label, about);
      words.append(label, " ");
    }
    words.append(text);
    item.append(dot, words);
    list.append(item);
  }
  return list;
}

// "Sender's domain:" — or null when the reason is about the link / the sender itself.
export function aboutKey(reason) {
  return reason.about === "senderDomain" ? "aboutSenderDomain" : null;
}

function capital(text) {
  return text ? text[0].toUpperCase() + text.slice(1) : "";
}
