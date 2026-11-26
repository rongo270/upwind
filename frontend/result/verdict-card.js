// The grade card at the top of the result - ONE grade for the whole email:
//   ⛔ VERY HIGH RISK · 94/100        ███████████████████░   (a bar in the level's colour)
//   Phishing - dangerous: don't click, don't reply, don't open its files
//   Why: a fake sender with wording that pushes you; it gives you a risky link
//   [Sender High risk] [Wording Medium risk] [Links High risk] [Files -]    → verdict-chips.js
//   The strongest signs:  • Sender  The name says PayPal, but …   • Links · link #2  looks like PayPal …
//   Not checked:  the sender - pasted text has no headers …
// The grade itself is made by the server (backend/verdict/). Everything goes in as plain text.
// Copy / Download on the card: tab-actions/verdict-text.js (the same summary the terminal script prints).
//
// Called by: result/show-result.js (showVerdictCard / hideVerdictCard)
// Uses:      result/verdict-display.js (which text key), result/verdict-chips.js (the part chips),
//            result/risk-display.js (levelKey, reasonText, aboutKey), language/translate.js
import { setTranslatedText } from "../language/translate.js";
import { aboutKey, levelKey, reasonText } from "./risk-display.js";
import { showVerdictChips } from "./verdict-chips.js";
import { headlineKey, notCheckedKey, noteKey, signPlace, storyKey } from "./verdict-display.js";

const ICONS = { veryHigh: "⛔", high: "⚠", medium: "⚠", low: "ⓘ" };

export function showVerdictCard(verdict) {
  const card = document.getElementById("verdict-card");
  card.hidden = !verdict;
  if (!verdict) return;
  card.className = `verdict-card level-${verdict.level}`;

  showHeadline(verdict);
  showWhy(verdict.stories);
  showTextList("verdict-notes", verdict.notes.map((note) => [noteKey(note), note.values]));
  showVerdictChips(verdict.areas);                                       // → verdict-chips.js
  showStrongestSigns(verdict.topReasons, verdict.moreReasons);
  showTextList("verdict-not-checked", verdict.notChecked.map((item) => [notCheckedKey(item), item.values]));
  document.getElementById("verdict-not-checked-box").hidden = verdict.notChecked.length === 0;
}

export function hideVerdictCard() {
  document.getElementById("verdict-card").hidden = true;
}

// "⛔ VERY HIGH RISK · 94/100", the bar, and what it means.
function showHeadline(verdict) {
  document.getElementById("verdict-icon").textContent = ICONS[verdict.level];
  setTranslatedText(document.getElementById("verdict-level"), levelKey(verdict.level));
  setTranslatedText(document.getElementById("verdict-score"), "verdictScore", { score: verdict.score });
  document.getElementById("verdict-bar-fill").style.width = `${verdict.score}%`;
  setTranslatedText(document.getElementById("verdict-words"), headlineKey(verdict.level));
}

// "Why: <story>; <story>" - each story is its own text, so it follows the language switch.
function showWhy(stories) {
  const line = document.getElementById("verdict-why");
  line.hidden = stories.length === 0;
  const label = document.createElement("strong");
  setTranslatedText(label, "verdictWhy");
  const parts = [label];
  stories.forEach((story, index) => {
    const text = document.createElement("span");
    setTranslatedText(text, storyKey(story));
    parts.push(index === 0 ? " " : "; ", text);
  });
  line.replaceChildren(...parts);
}

// The strongest signs: a coloured dot, WHERE ("Links · link #2"), then the reason.
function showStrongestSigns(signs, more) {
  document.getElementById("verdict-signs-box").hidden = signs.length === 0;
  document.getElementById("verdict-signs").replaceChildren(...signs.map(makeSignItem));
  const moreLine = document.getElementById("verdict-more");
  moreLine.hidden = more === 0;
  if (more) setTranslatedText(moreLine, "verdictMore", { count: more });
}

function makeSignItem(sign) {
  const item = document.createElement("li");
  item.className = `strength-${sign.strength}`;
  const dot = document.createElement("span");
  dot.className = "reason-dot";
  dot.setAttribute("aria-hidden", "true");

  const place = document.createElement("span");
  place.className = "verdict-sign-place";
  signPlace(sign).forEach((piece, index) => {                           // → verdict-display.js
    if (index > 0) place.append(" · ");
    const span = document.createElement("span");
    if (piece.key) setTranslatedText(span, piece.key, piece.values);
    else span.textContent = piece.text;                                  // the email's own file name
    place.append(span);
  });

  const words = document.createElement("span");
  const about = aboutKey(sign);
  if (about) {
    const label = document.createElement("span");
    label.className = "reason-about";
    setTranslatedText(label, about);
    words.append(label, " ");
  }
  const text = document.createElement("span");
  setTranslatedText(text, ...reasonText(sign));                         // → risk-display.js
  words.append(text);
  item.append(dot, place, words);
  return item;
}

// A list of texts: [[key, values], …] → <li> each (notes, "not checked").
function showTextList(id, texts) {
  const list = document.getElementById(id);
  list.hidden = texts.length === 0;
  list.replaceChildren(...texts.map(([key, values]) => {
    const item = document.createElement("li");
    setTranslatedText(item, key, values);
    return item;
  }));
}
