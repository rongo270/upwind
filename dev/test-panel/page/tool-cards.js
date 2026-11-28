// tool-cards.js - one card per test tool: reads its options and starts it when Run is pressed.
// The server checks every option again and builds the command itself (../tool_commands.py).
// Called by: main.js (setupToolCards), live-output.js + target-switch.js (updateRunButtons)
// Uses: panel-api.js (startTool), target-switch.js (getChosenTarget), live-output.js (showPanelProblem), texts.js

import { startTool } from "./panel-api.js";
import { getChosenTarget } from "./target-switch.js";
import { showPanelProblem } from "./live-output.js";
import { PANEL_TEXTS } from "./texts.js";

let aToolIsRunning = false;

export function setupToolCards() {
  for (const card of document.querySelectorAll(".tool-card")) {
    card.querySelector(".run-button").addEventListener("click", () => runToolOfCard(card));
  }
}

// Run buttons are off while a tool runs (one at a time) and on the AWS-only cards when "This Mac" is chosen.
export function updateRunButtons(running = aToolIsRunning) {
  aToolIsRunning = running;
  for (const card of document.querySelectorAll(".tool-card")) {
    card.querySelector(".run-button").disabled = running || card.classList.contains("switched-off");
  }
}

async function runToolOfCard(card) {
  updateRunButtons(true);   // no double press while the server starts it
  const answer = await startTool(card.dataset.tool, getChosenTarget(), getCardOptions(card));
  if (answer.error) {
    updateRunButtons(false);
    showPanelProblem(`${PANEL_TEXTS.couldNotStart} ${answer.error}`);
  }
}

// Every input of the card by its name: { rounds: "3" } / { steps: "10 25", seconds: "60" } / { kind: "flood" }
function getCardOptions(card) {
  const options = {};
  for (const input of card.querySelectorAll("input[name], select[name]")) {
    if (input.type === "radio" && !input.checked) continue;
    options[input.name] = input.value;
  }
  return options;
}
