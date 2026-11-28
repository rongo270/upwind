// panel-api.js - talking to the panel's server (../panel_server.py). Every answer → { data } or { error }.
// Called by: tool-cards.js, run-controls.js, live-output.js · Uses: texts.js

import { PANEL_TEXTS } from "./texts.js";

export function startTool(tool, target, options) {
  return postToPanel("/api/run", { tool, target, options });
}

export function pressEnter() {
  return postToPanel("/api/enter", {});
}

export function stopTool() {
  return postToPanel("/api/stop", {});
}

export async function fetchOutput(runNumber, fromLetter) {
  return askPanel(`/api/output?run=${runNumber}&from=${fromLetter}`, {});
}

function postToPanel(path, body) {
  return askPanel(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },  // the server accepts button presses only as JSON
    body: JSON.stringify(body),
  });
}

async function askPanel(path, request) {
  let answer;
  try {
    answer = await fetch(path, request);
  } catch {
    return { error: PANEL_TEXTS.panelNotAnswering };
  }
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) {
    return { error: data.error || PANEL_TEXTS.panelNotAnswering };
  }
  return { data };
}
