// The words of the whole-email grade — SHARED by the card on the page and its Copy / Download text,
// so both always say the same. The grade comes from the server (backend/verdict/score_email.py):
//   email.verdict = { score, level, areas: { sender, wording, links, files }, stories, topReasons,
//                     moreReasons, notChecked, notes }
//   each area = { level: "none" | "low" | "medium" | "high" | "veryHigh", count, risky, lowered }
// Every text is a key in language/texts.js — this file only says WHICH key.
//
// Called by: result/verdict-card.js, result/verdict-chips.js, tab-actions/verdict-text.js
// Uses:      nothing of ours

export const AREAS = ["sender", "wording", "links", "files"];

const AREA_TITLE_KEYS = { sender: "senderTitle", wording: "wordingTitle", links: "tabLinks", files: "tabFiles" };
const AREA_TABS = { sender: "headers", wording: "content", links: "links", files: "files" };

// "Sender" / "Wording" / "Links" / "Files"
export function areaTitleKey(area) {
  return AREA_TITLE_KEYS[area];
}

// The result tab that shows this part: sender → Headers, wording → Content, links → Links, files → Files.
export function areaTab(area) {
  return AREA_TABS[area];
}

// "Phishing — dangerous: …" / "Likely phishing" / "Suspicious — be careful" / "No warning signs found …"
export function headlineKey(level) {
  return `verdict${capital(level)}`;
}

// linkPhishing → "it pushes you to act and gives you a risky link"
export function storyKey(story) {
  return `story${capital(story)}`;
}

// { code: "wordingLowered" } → "noteWordingLowered"
export function noteKey(note) {
  return `note${capital(note.code)}`;
}

// { code: "noSender" } → "notCheckedNoSender"
export function notCheckedKey(item) {
  return `notChecked${capital(item.code)}`;
}

// Where a strong sign was: "Sender" · "Links · link #2" · "Files · invoice.pdf".
// Pieces: { key, values } is a text to translate; { text } is the email's own data (a file name) — never translated.
export function signPlace(sign) {
  const pieces = [{ key: areaTitleKey(sign.area), values: {} }];
  if (sign.link) pieces.push({ key: "verdictLinkNumber", values: { number: sign.link } });
  else if (sign.file) pieces.push({ text: sign.file });
  return pieces;
}

function capital(text) {
  return text ? text[0].toUpperCase() + text.slice(1) : "";
}
