// The small line under the result after a scan:
//   "✓ Saved to your History"
//   or, when the database is down: "History isn't available right now, so this scan wasn't saved."
//
// Called by: scan/scan-button.js (hide when a scan starts, show after it), history/open-saved-email.js (hide)
import { setTranslatedText } from "../language/translate.js";

// savedId = the email's ID in History (from the server's reply), or null when it wasn't saved
export function showSavedNote(savedId) {
  const note = document.getElementById("history-saved-note");
  setTranslatedText(note, savedId ? "savedNoteSaved" : "savedNoteNotSaved");
  note.classList.toggle("is-warning", !savedId);
  note.hidden = false;
}

export function hideSavedNote() {
  document.getElementById("history-saved-note").hidden = true;
}
