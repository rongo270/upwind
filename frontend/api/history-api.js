// Talks to the History addresses on our server (backend/api/history_route.py).
// The browser's visitor cookie is sent by itself - the server only ever answers with THIS browser's emails.
// Each function answers { data } or { errorKey } (see call-server.js).
//
// Called by: history/saved-emails-list.js, history/open-saved-email.js
// Uses:      api/call-server.js
import { callServer } from "./call-server.js";

// data = { emails: [{ id, scannedAt, fileName, sender, subject, level, score, canOpen }] } - newest first
export function fetchSavedEmails() {
  return callServer("/api/history");
}

// data = { id, scannedAt, fileName, result } - result is the same as a fresh scan's
export function fetchSavedEmail(id) {
  return callServer(`/api/history/${encodeURIComponent(id)}`);
}

export function deleteSavedEmail(id) {
  return callServer(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" });
}

// data = { deleted: how many }
export function deleteAllSavedEmails() {
  return callServer("/api/history", { method: "DELETE" });
}
