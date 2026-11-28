// run-controls.js - the two buttons above the output: Stop (like Ctrl+C) and "Start the break" (the Enter that
// break-it waits for before it breaks anything).
// Called by: main.js (setupRunControls), live-output.js (showRunControls) · Uses: panel-api.js

import { pressEnter, stopTool } from "./panel-api.js";

export function setupRunControls() {
  document.querySelector(".stop-button").addEventListener("click", () => {
    document.querySelector(".stop-button").disabled = true;
    stopTool();
  });
  document.querySelector(".enter-button").addEventListener("click", () => {
    document.querySelector(".enter-button").hidden = true;
    pressEnter();
  });
}

// state = the server's answer (running, waitsForEnter, stopping)
export function showRunControls(state) {
  document.querySelector(".stop-button").disabled = !state.running || state.stopping;
  document.querySelector(".enter-button").hidden = !state.waitsForEnter;
}
