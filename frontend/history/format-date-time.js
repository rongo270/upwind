// A date and time, written the same way in both languages: 26/11/2026, 10:42
// (in the person's own time zone — the server sends the exact moment).
//
// Called by: history/saved-emails-list.js, history/open-saved-email.js, activity/activity-list.js

const DATE_TIME = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit",
});

export function formatDateTime(isoText) {
  return DATE_TIME.format(new Date(isoText));
}
