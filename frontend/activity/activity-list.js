// The "Activity" tab of the History window: what this browser did, newest first -
//   26/11/2026, 10:42   Scanned invoice.eml - 72/100, in 412 ms   [High risk]
//   26/11/2026, 10:42   Uploaded a file · 12 KB
// One text per action code (the codes: backend/activity_log/action_codes.py). Plain text only.
//
// Called by: history/history-window.js (showActivity - when the window opens and when the tab is clicked)
// Uses:      api/activity-api.js, history/format-date-time.js, result/risk-display.js (the level badge),
//            result/format-size.js
import { setTranslatedText, translate } from "../language/translate.js";
import { fetchActivity } from "../api/activity-api.js";
import { formatDateTime } from "../history/format-date-time.js";
import { makeLevelBadge } from "../result/risk-display.js";
import { formatSize } from "../result/format-size.js";

const FAILED_KEYS = {
  errorTooBig: "activityFailedTooBig",
  errorEmptyFile: "activityFailedEmpty",
  errorTooComplex: "activityFailedTooComplex",
  errorCannotParse: "activityFailedCannotParse",
};

// action code → [text key, values, the level badge to add (or null)]
const LINE_FOR = {
  emailUploaded: ({ details }) => [
    details.source === "paste" ? "activityEmailPasted" : "activityEmailUploaded", { size: formatSize(details.size ?? 0) }, null],
  scanFinished: (action) => [
    "activityScanFinished",
    { name: emailName(action), score: action.details.score, ms: (action.details.milliseconds ?? 0).toLocaleString("en-US") },
    action.details.riskLevel],
  scanFailed: ({ details }) => [FAILED_KEYS[details.errorCode] ?? "activityFailedCannotParse", {}, null],
  savedEmailOpened: (action) => ["activitySavedEmailOpened", { name: emailName(action) }, null],
  savedEmailDeleted: () => ["activitySavedEmailDeleted", {}, null],
  historyCleared: ({ details }) => ["activityHistoryCleared", { count: details.count ?? 0 }, null],
  exactLinkCopied: (action) => [
    "activityExactLinkCopied", { number: action.details.linkNumber, name: emailName(action) }, action.details.linkLevel],
};

export async function showActivity() {
  const list = document.getElementById("history-activity-list");
  list.replaceChildren();
  showStatus("historyLoading");

  const { data, errorKey } = await fetchActivity();  // → api/activity-api.js
  if (errorKey) {
    showStatus(errorKey);
    return;
  }
  const items = data.actions.filter((action) => LINE_FOR[action.action]).map(makeActivityItem);
  if (items.length === 0) {
    showStatus("activityEmpty");
    return;
  }
  document.getElementById("history-activity-status").hidden = true;
  list.replaceChildren(...items);
}

function makeActivityItem(action) {
  const [key, values, level] = LINE_FOR[action.action](action);

  const item = document.createElement("li");
  item.className = `activity-item is-${action.action}`;

  const when = document.createElement("span");
  when.className = "activity-when";
  when.textContent = formatDateTime(action.happenedAt);

  const text = document.createElement("span");
  text.className = "activity-text";
  setTranslatedText(text, key, values);

  item.append(when, text);
  if (level) item.append(makeLevelBadge(level));  // → result/risk-display.js
  return item;
}

// The email's file name or subject - or "a pasted email" / "an email" (deleted, or never saved).
// (The language can't change while the window is open - the window covers the switch - so a
// translated fallback here is always in the right language.)
function emailName(action) {
  if (action.emailName) return action.emailName;
  return translate(action.emailId ? "activityAPastedEmail" : "activityAnEmail");
}

function showStatus(key) {
  const status = document.getElementById("history-activity-status");
  setTranslatedText(status, key);
  status.hidden = false;
}
