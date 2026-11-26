// The four part chips on the grade card:  [Sender  High risk] [Wording  Medium risk] [Links  High risk] [Files -]
// Clicking a chip opens that part's tab: Sender → Headers, Wording → Content, Links → Links, Files → Files.
// The Links chip also sets the Links filter to the risky links (High, or Medium), so you see them first.
// A part with nothing to check ("-": no headers, no links, no files) can't be clicked.
//
// Called by: result/verdict-card.js (showVerdictChips)
// Uses:      result/verdict-display.js (the parts, their titles and tabs), result/risk-display.js (the badge),
//            result/links-filter.js (setLinksFilter), tabs/tabs.js (openTab), language/translate.js
import { setTranslatedText } from "../language/translate.js";
import { openTab } from "../tabs/tabs.js";
import { makeLevelBadge } from "./risk-display.js";
import { setLinksFilter } from "./links-filter.js";
import { AREAS, areaTab, areaTitleKey } from "./verdict-display.js";

export function showVerdictChips(areas) {
  const chips = AREAS.map((area) => makeChip(area, areas[area]));
  document.getElementById("verdict-chips").replaceChildren(...chips);
}

function makeChip(area, part) {
  const chip = document.createElement("button");
  chip.type = "button";
  chip.className = `verdict-chip level-${part.level}`;
  chip.dataset.area = area;

  const title = document.createElement("span");
  title.className = "verdict-chip-title";
  setTranslatedText(title, areaTitleKey(area));

  if (part.level === "none") {
    const dash = document.createElement("span");
    dash.className = "verdict-chip-none";
    dash.textContent = "-";
    chip.append(title, dash);
    chip.disabled = true;
    return chip;
  }
  chip.append(title, makeLevelBadge(part.level));       // → risk-display.js
  chip.addEventListener("click", () => openPartTab(area, part));
  return chip;
}

function openPartTab(area, part) {
  if (area === "links") setLinksFilter(riskiestFilter(part.level));   // → links-filter.js
  openTab("result-tabs", areaTab(area));                               // → tabs/tabs.js
  const tab = document.getElementById(`tab-${areaTab(area)}`);
  tab.scrollIntoView({ behavior: "smooth", block: "start" });
  tab.focus({ preventScroll: true });
}

// High / Very high links → the "High" filter; Medium → "Medium"; nothing risky → "All".
function riskiestFilter(level) {
  if (level === "high" || level === "veryHigh") return "high";
  return level === "medium" ? "medium" : "all";
}
