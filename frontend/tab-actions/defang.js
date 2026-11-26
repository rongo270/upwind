// "Defangs" links: makes them safe to paste anywhere - they can't turn into a clickable link.
//   https://evil.com/login     → hxxps://evil[.]com/login
//   mailto:bob@evil.com        → mailto:bob@evil[.]com
//   http://192.168.1.1/x       → hxxp://192[.]168[.]1[.]1/x
// This is how security teams share dangerous links.
//
// Called by: tab-actions/tab-text.js

const URL_PARTS = /^([a-z][a-z0-9+.\-]*):(\/\/)?([^/?#]*)([\s\S]*)$/i;
const LINKS_IN_TEXT = /\b(?:https?|ftp):\/\/[^\s<>"']+/gi;

export function defangUrl(url) {
  const parts = url.match(URL_PARTS);
  if (!parts) return url.replace(/\./g, "[.]");
  const [, scheme, slashes = "", host, rest] = parts;

  if (scheme.toLowerCase() === "mailto") {
    return "mailto:" + (host + rest).replace(/@([^?]*)/, (_all, domain) => "@" + domain.replace(/\./g, "[.]"));
  }
  const safeScheme = scheme.replace(/^http/i, "hxxp").replace(/^ftp$/i, "fxp");
  return `${safeScheme}:${slashes}${host.replace(/\./g, "[.]")}${rest}`;
}

// Defangs every full link inside a longer text (headers, message text, …), and "www.".
export function defangLinksInText(text) {
  return text.replace(LINKS_IN_TEXT, defangUrl).replace(/\bwww\./gi, "www[.]");
}
