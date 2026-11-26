// Talks to the Activity addresses on our server (backend/api/activity_route.py).
//   fetchActivity  — this browser's activity, newest first (the Activity list in the History window)
//   reportAction   — tells the server about something only the page sees (e.g. "exactLinkCopied").
//                    The server accepts only a fixed list of actions and fields.
//
// Called by: activity/activity-list.js, activity/report-risky-copy.js
// Uses:      api/call-server.js
import { callServer } from "./call-server.js";

// data = { actions: [{ happenedAt, action, emailId, emailName, details }] }
export function fetchActivity() {
  return callServer("/api/activity");
}

// Fire and forget: the person never waits for it, and a failure changes nothing on the page.
// keepalive lets it finish even if the page is closed right after.
export function reportAction(fields) {
  callServer("/api/activity", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(fields),
    keepalive: true,
  });
}
