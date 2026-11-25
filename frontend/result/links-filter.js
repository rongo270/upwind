// The risk filter on top of the Links tab:  All (12) · High (3) · Medium (2) · Low (7)
// Clicking one shows only those links. The others are hidden, not removed — so every link keeps
// its number (the same as the tags in the reader view), and the order stays the email's order.
// A button with nothing to show (count 0) can't be clicked. A new scan starts again at "All".
//
// Called by: result/links-tab.js (showLinksFilter — after the list is drawn),
//            tab-actions/tab-text.js (isShownByFilter — Copy / Download take only what is shown)
// Uses:      result/link-risk-display.js (levelOf, isAtLeast), language/translate.js
import { setTranslatedText } from "../language/translate.js";
import { isAtLeast, levelOf } from "./link-risk-display.js";

const FILTERS = [
  { name: "all", key: "filterAll", matches: () => true },
  { name: "high", key: "filterHigh", matches: (link) => isAtLeast(levelOf(link), "high") },   // also "very high"
  { name: "medium", key: "filterMedium", matches: (link) => levelOf(link) === "medium" },
  { name: "low", key: "filterLow", matches: (link) => levelOf(link) === "low" },
];

let currentFilter = "all";
let currentLinks = [];

export function showLinksFilter(links) {
  currentFilter = "all";
  currentLinks = links;
  const bar = document.getElementById("links-filter");
  bar.hidden = links.length === 0;
  bar.replaceChildren(...FILTERS.map((filter) => makeButton(filter, links)));
  applyFilter();
}

// Is this link shown right now? (Copy / Download use this, so they take only what you see.)
export function isShownByFilter(link) {
  return FILTERS.find((filter) => filter.name === currentFilter).matches(link);
}

function makeButton(filter, links) {
  const count = links.filter(filter.matches).length;
  const button = document.createElement("button");
  button.type = "button";
  button.className = `links-filter-button filter-${filter.name}`;
  button.dataset.filter = filter.name;
  button.disabled = count === 0 && filter.name !== "all";
  setTranslatedText(button, filter.key, { count });
  button.addEventListener("click", () => {
    currentFilter = filter.name;
    applyFilter();
  });
  return button;
}

function applyFilter() {
  for (const button of document.querySelectorAll("#links-filter .links-filter-button")) {
    button.setAttribute("aria-pressed", String(button.dataset.filter === currentFilter));
  }
  const items = document.querySelectorAll("#links-list .link-item");
  currentLinks.forEach((link, index) => {
    if (items[index]) items[index].hidden = !isShownByFilter(link);
  });
}
