// live-output.js - the output box: asks the server for the new lines twice a second and adds them (as plain
// text only), each line coloured by what it says (✓ green, ✗ red, ! yellow, RINGING red, the command grey).
// Above it, the status line: running / waiting for Enter / finished OK / finished with problems / stopped.
// Called by: main.js (startWatchingOutput), tool-cards.js (showPanelProblem)
// Uses: panel-api.js (fetchOutput), run-controls.js (showRunControls), tool-cards.js (updateRunButtons), texts.js

import { fetchOutput } from "./panel-api.js";
import { showRunControls } from "./run-controls.js";
import { updateRunButtons } from "./tool-cards.js";
import { PANEL_TEXTS, formatRunTime } from "./texts.js";

const ASK_EVERY_MS = 500;

let shownRun = null;     // which run the box shows (the server counts 1, 2, 3 ...)
let shownLetters = 0;    // how much of its output the box already has
let unfinishedLine = ""; // the last line, until its end arrives

export function startWatchingOutput() {
  askForNewOutput();
}

// A problem from the panel itself (e.g. "Steps: 1 to 8 numbers ..."), shown as a red line in the box.
export function showPanelProblem(text) {
  addLine(text, "line-bad");
  scrollToEnd();
}

async function askForNewOutput() {
  const answer = await fetchOutput(shownRun ?? 0, shownLetters);
  if (answer.error) {
    setStatus(answer.error, "status-bad");
  } else {
    showOutput(answer.data);
  }
  setTimeout(askForNewOutput, ASK_EVERY_MS);
}

function showOutput(state) {
  if (state.runNumber !== shownRun) {   // a new run (or the page was reloaded): start the box again
    shownRun = state.runNumber;
    shownLetters = 0;
    unfinishedLine = "";
    document.querySelector(".output-box").textContent = "";
  }
  if (state.text) {
    const wasAtEnd = isScrolledToEnd();
    addText(state.text);
    if (wasAtEnd) scrollToEnd();
  }
  shownLetters = state.next;
  showStatus(state);
  showRunControls(state);   // → run-controls.js
  updateRunButtons(state.running);   // → tool-cards.js
}

function showStatus(state) {
  const tool = toolTitle(state.tool);
  if (state.runNumber === 0) {
    setStatus(PANEL_TEXTS.nothingRunYet, "");
  } else if (state.stopping) {
    setStatus(PANEL_TEXTS.stopping(tool), "status-running");
  } else if (state.waitsForEnter) {
    setStatus(PANEL_TEXTS.waitingForEnter(tool), "status-waiting");
  } else if (state.running) {
    setStatus(PANEL_TEXTS.running(tool, formatRunTime(state.seconds)), "status-running");
  } else if (state.stoppedByYou) {
    setStatus(PANEL_TEXTS.stopped(tool), "status-waiting");
  } else if (state.exitCode === 0) {
    setStatus(PANEL_TEXTS.finishedOk(tool), "status-ok");
  } else {
    setStatus(PANEL_TEXTS.finishedWithProblems(tool, state.exitCode), "status-bad");
  }
}

function setStatus(text, colour) {
  const status = document.querySelector(".run-status");
  status.textContent = text;
  status.className = `run-status ${colour}`;
}

function toolTitle(tool) {   // "check-site" → "Check site" (the card's title)
  return document.querySelector(`.tool-card[data-tool="${CSS.escape(tool || "")}"] h2`)?.textContent || tool;
}

// ── The lines ─────────────────────────────────────────────────────────────────────────────────────────────

function addText(text) {
  const lines = (unfinishedLine + text).split("\n");
  unfinishedLine = lines.pop();   // no "\n" yet: it waits for the rest
  document.querySelector(".output-box .line-unfinished")?.remove();
  for (const line of lines) {
    addLine(line, lineColour(line));
  }
  if (unfinishedLine) {
    addLine(unfinishedLine, "line-unfinished");
  }
}

function addLine(text, colour) {
  const line = document.createElement("span");
  line.className = colour;
  line.textContent = `${text}\n`;   // plain text, never HTML
  document.querySelector(".output-box").append(line);
}

function lineColour(line) {
  const start = line.trimStart();
  if (start.startsWith("$ ")) return "line-command";
  if (start.startsWith("✓") || start === "All passed." || start.includes("→ HELD")) return "line-ok";
  if (start.startsWith("✗") || /^\d+ failed\.$/.test(start) || line.includes("RINGING")
      || start.includes("did NOT hold")) return "line-bad";
  if (start.startsWith("!")) return "line-warn";
  if (/^\d+\. /.test(line) || /^Step \d+:/.test(start)) return "line-heading";
  if (start.startsWith("(Finished after")) return "line-command";
  return "";
}

function isScrolledToEnd() {
  const box = document.querySelector(".output-box");
  return box.scrollHeight - box.scrollTop - box.clientHeight < 40;
}

function scrollToEnd() {
  const box = document.querySelector(".output-box");
  box.scrollTop = box.scrollHeight;
}
