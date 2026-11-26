// Sends the email to our backend (POST /api/parse) and gets it back split into parts.
// Answers either { email: {headers, content, files, warnings, verdict, …, savedId} }
//             or { errorKey, values } — the key is a text in language/texts.js.
// A chosen file's name goes along in the X-File-Name header, for the History list
// (%-encoded: a header can only carry plain English letters). savedId = null → not saved to History.
import { formatSize } from "../result/format-size.js";

const MAX_EMAIL_BYTES = 25 * 1024 * 1024; // same limit as backend/email_parsing/limits.py

// body = the chosen File, or the pasted text
export async function parseEmailOnServer(body) {
  const size = body instanceof Blob ? body.size : new Blob([body]).size;
  if (size > MAX_EMAIL_BYTES) return tooBig();

  let response;
  try {
    const headers = body instanceof File ? { "X-File-Name": encodeURIComponent(body.name) } : {};
    response = await fetch("/api/parse", { method: "POST", body, headers });
  } catch {
    return { errorKey: "errorServer" }; // the server isn't running, or no network
  }

  let reply = null;
  try {
    reply = await response.json();
  } catch {}

  if (response.ok && reply) return { email: reply };
  if (reply?.errorKey === "errorTooBig") return tooBig();
  return { errorKey: reply?.errorKey ?? "errorServer" };
}

function tooBig() {
  return { errorKey: "errorTooBig", values: { limit: formatSize(MAX_EMAIL_BYTES) } };
}
