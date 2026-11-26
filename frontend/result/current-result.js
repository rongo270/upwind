// Remembers the last scan result, for the buttons that need it after the result is shown:
// Copy / Download on every tab (tab-actions/), the reader view (reader-view/), and the
// "copied a risky link" report (activity/report-risky-copy.js).
// This is only the page's memory — "Scan another email" forgets it. (The History is kept by the server.)
//
// Called by: result/show-result.js (remember / forget),
//            tab-actions/tab-actions.js, reader-view/reader-view.js, activity/report-risky-copy.js (read it).

let current = null;

// result = { email (the server's reply — email.savedId = its ID in History, or null),
//            rawText (null for an email opened from History — the original isn't kept),
//            file (the chosen File, or null), savedFileName (opened from History: its file name, or null) }
export function rememberResult(result) {
  current = result;
}

export function getCurrentResult() {
  return current;
}

export function forgetResult() {
  current = null;
}
