// Remembers the last scan result, for the buttons that need it after the result is shown:
// Copy / Download on every tab (tab-actions/) and the reader view (reader-view/).
// Nothing is saved anywhere — "Scan another email" forgets it.
//
// Called by: result/show-result.js (remember / forget),
//            tab-actions/tab-actions.js and reader-view/reader-view.js (read it).

let current = null;

// result = { email (the server's reply), rawText, file (the chosen File, or null when pasted) }
export function rememberResult(result) {
  current = result;
}

export function getCurrentResult() {
  return current;
}

export function forgetResult() {
  current = null;
}
