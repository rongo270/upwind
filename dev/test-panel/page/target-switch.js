// target-switch.js - the "Test: Our AWS site / This Mac" switch. This Mac: the AWS-only cards are switched off,
// and the load test's steps become small ones (the Mac is one computer, not 2 servers).
// Called by: main.js (setupTargetSwitch), tool-cards.js (getChosenTarget) · Uses: tool-cards.js (updateRunButtons)

import { updateRunButtons } from "./tool-cards.js";

export function getChosenTarget() {
  return document.querySelector('input[name="target"]:checked').value;   // "aws" or "mac"
}

export function setupTargetSwitch() {
  for (const choice of document.querySelectorAll('input[name="target"]')) {
    choice.addEventListener("change", showChosenTarget);
  }
  showChosenTarget();
}

function showChosenTarget() {
  const target = getChosenTarget();
  for (const note of document.querySelectorAll(".target-note")) {
    note.hidden = note.dataset.shownFor !== target;
  }
  for (const card of document.querySelectorAll(".tool-card[data-aws-only]")) {
    card.classList.toggle("switched-off", target !== "aws");
  }
  useLoadTestDefaults(target);
  updateRunButtons();
}

function useLoadTestDefaults(target) {
  const steps = document.querySelector('.tool-card[data-tool="load-test"] input[name="steps"]');
  steps.value = target === "aws" ? steps.dataset.awsValue : steps.dataset.macValue;
  const seconds = document.querySelector(`.tool-card[data-tool="load-test"] option[data-${target}-choice]`);
  seconds.selected = true;
}
