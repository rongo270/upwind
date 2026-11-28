// texts.js - every sentence the panel's JS writes into the page (the rest of the page text is in index.html).
// Called by: panel-api.js, live-output.js, tool-cards.js · Uses: nothing

export const PANEL_TEXTS = {
  nothingRunYet: "Pick a test and press Run. Its output shows up here, live.",
  running: (tool, time) => `Running: ${tool} - ${time}`,
  waitingForEnter: (tool) => `${tool} is waiting: read what will happen below, then press "Start the break" `
    + `(or Stop to cancel).`,
  stopping: (tool) => `Stopping ${tool} ...`,
  finishedOk: (tool) => `${tool} finished - all OK.`,
  finishedWithProblems: (tool, exitCode) => `${tool} finished with problems (exit code ${exitCode}) - see the ✗ lines.`,
  stopped: (tool) => `${tool} was stopped.`,
  panelNotAnswering: "The panel's server doesn't answer - double-click Test Panel.app again.",
  couldNotStart: "Couldn't start it:",
};

export function formatRunTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  return minutes > 0 ? `${minutes} min ${seconds % 60} s` : `${seconds} s`;
}
