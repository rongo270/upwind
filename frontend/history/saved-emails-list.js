// The "My emails" tab of the History window: this browser's saved emails, newest first.
// Each one: level badge, score, date — subject — sender · file name — and Open / Delete.
// At the bottom: "Delete all" (asks first). Loaded fresh from the server every time the window opens.
// Email data is shown as plain text only (textContent), never as HTML.
//
// Called by: history/history-window.js (setupSavedEmailsList, showSavedEmails)
// Uses:      api/history-api.js, history/open-saved-email.js, history/format-date-time.js,
//            result/risk-display.js (the level badge)
import { setTranslatedText, translate } from "../language/translate.js";
import { deleteAllSavedEmails, deleteSavedEmail, fetchSavedEmails } from "../api/history-api.js";
import { makeLevelBadge } from "../result/risk-display.js";
import { openSavedEmail } from "./open-saved-email.js";
import { formatDateTime } from "./format-date-time.js";

let afterOpening = () => {};

// onOpened = what to do after an email was opened (the window closes itself)
export function setupSavedEmailsList({ onOpened }) {
  afterOpening = onOpened;
  document.getElementById("history-delete-all").addEventListener("click", deleteAll);
}

export async function showSavedEmails() {
  const list = document.getElementById("history-emails-list");
  list.replaceChildren();
  document.getElementById("history-delete-all").hidden = true;
  showStatus("historyLoading");

  const { data, errorKey } = await fetchSavedEmails();  // → api/history-api.js
  if (errorKey) {
    showStatus(errorKey);
    return;
  }
  if (data.emails.length === 0) {
    showStatus("historyEmpty");
    return;
  }
  hideStatus();
  list.replaceChildren(...data.emails.map(makeEmailItem));
  document.getElementById("history-delete-all").hidden = false;
}

function makeEmailItem(saved) {
  const item = document.createElement("li");
  item.className = "saved-email";

  const top = document.createElement("div");
  top.className = "saved-email-top";
  const score = document.createElement("span");
  score.className = "saved-email-score";
  setTranslatedText(score, "verdictScore", { score: saved.score });
  const when = document.createElement("span");
  when.className = "saved-email-when";
  when.textContent = formatDateTime(saved.scannedAt);
  top.append(makeLevelBadge(saved.level), score, when);  // → result/risk-display.js

  const subject = document.createElement("div");
  subject.className = "saved-email-subject";
  subject.append(plainText(saved.subject, "historyNoSubject"));

  const from = document.createElement("div");
  from.className = "saved-email-from";
  from.append(plainText(saved.sender, null), " · ", plainText(saved.fileName, "historyPasted"));

  item.append(top, subject, from, makeButtons(saved));
  return item;
}

// Email text as plain text, in <bdi> so a Hebrew subject stays readable on the English page (and back).
// Empty → the fallback text key (e.g. "(no subject)").
function plainText(text, fallbackKey) {
  const isolated = document.createElement("bdi");
  if (text) isolated.textContent = text;
  else if (fallbackKey) setTranslatedText(isolated, fallbackKey);
  return isolated;
}

function makeButtons(saved) {
  const buttons = document.createElement("div");
  buttons.className = "saved-email-buttons";

  if (saved.canOpen) {
    buttons.append(makeButton("historyOpen", "is-main", async () => {
      const errorKey = await openSavedEmail(saved.id);  // → open-saved-email.js
      if (errorKey) showStatus(errorKey);
      else afterOpening();
    }));
  } else {
    const note = document.createElement("span");
    note.className = "saved-email-cant-open";
    setTranslatedText(note, "historyCantOpen");
    buttons.append(note);
  }

  buttons.append(makeButton("historyDelete", "", async () => {
    const { errorKey } = await deleteSavedEmail(saved.id);  // → api/history-api.js
    if (errorKey && errorKey !== "savedEmailNotFound") showStatus(errorKey);
    else showSavedEmails();
  }));
  return buttons;
}

function makeButton(labelKey, extraClass, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `saved-email-button ${extraClass}`.trim();
  setTranslatedText(button, labelKey);
  button.addEventListener("click", onClick);
  return button;
}

async function deleteAll() {
  if (!window.confirm(translate("historyConfirmDeleteAll"))) return;
  const { errorKey } = await deleteAllSavedEmails();  // → api/history-api.js
  if (errorKey) showStatus(errorKey);
  else showSavedEmails();
}

function showStatus(key) {
  const status = document.getElementById("history-emails-status");
  setTranslatedText(status, key);
  status.hidden = false;
}

function hideStatus() {
  document.getElementById("history-emails-status").hidden = true;
}
