// Opens a saved email from History in the normal result screen: the grade card, every tab and the
// reader view work exactly as after a fresh scan. Only the Raw tab is empty - the original isn't kept.
//
// Called by: history/saved-emails-list.js (the Open button)
// Uses:      api/history-api.js, result/show-result.js (showSavedResult), scan/scan-mode.js,
//            history/saved-note.js, history/format-date-time.js, tabs/tabs.js
import { fetchSavedEmail } from "../api/history-api.js";
import { showSavedResult } from "../result/show-result.js";
import { switchToResultMode } from "../scan/scan-mode.js";
import { openTab } from "../tabs/tabs.js";
import { hideSavedNote } from "./saved-note.js";
import { formatDateTime } from "./format-date-time.js";

// Answers null when it opened, or an error key (language/texts.js) when it couldn't.
export async function openSavedEmail(id) {
  const { data, errorKey } = await fetchSavedEmail(id);  // → api/history-api.js
  if (errorKey) return errorKey;

  hideSavedNote();
  openTab("result-tabs", "headers");
  showSavedResult(data, formatDateTime(data.scannedAt));  // → result/show-result.js
  switchToResultMode();                                   // → scan/scan-mode.js
  return null;
}
