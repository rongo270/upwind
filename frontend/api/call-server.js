// Calls one of our server's addresses and turns the reply into data - or an error key.
//   { data }       the server answered OK (data = its JSON, or null when it sent nothing back)
//   { errorKey }   a text key in language/texts.js: the server's own key (historyUnavailable,
//                  savedEmailNotFound …), or "errorServer" when the server can't be reached
// (The Scan button has its own caller, parse-email.js, with the 25 MB size check.)
//
// Called by: api/history-api.js, api/activity-api.js

export async function callServer(url, options = {}) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    return { errorKey: "errorServer" }; // the server isn't running, or no network
  }

  let reply = null;
  try {
    reply = await response.json();
  } catch {} // e.g. 204 No Content

  if (response.ok) return { data: reply };
  return { errorKey: reply?.errorKey ?? "errorServer" };
}
