// Puts text on the clipboard.
// The modern way only works on https:// or localhost; on plain http:// (e.g. later behind
// an AWS load balancer without https) the older way is used instead.
//
// Called by: tab-actions/tab-actions.js

export async function copyToClipboard(text) {
  if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {}
  }

  const box = document.createElement("textarea");
  box.value = text;
  box.setAttribute("readonly", "");
  box.style.position = "fixed";
  box.style.opacity = "0";
  document.body.append(box);
  box.select();
  let copied = false;
  try {
    copied = document.execCommand("copy");
  } catch {}
  box.remove();
  return copied;
}
