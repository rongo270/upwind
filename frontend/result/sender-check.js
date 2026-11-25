// The sender box at the top of the Headers tab: is the sender who they say they are?
// The server decides it (backend/sender_risk/) and sends:
//   email.sender = { level: "low" | "medium" | "high", reasons: [{ code, strength, values }] }
//   — or null for pasted text without headers (then the box is hidden).
// Shown: "Sender  [High risk]", then the reasons, strongest first.
//
// Called by: result/show-result.js
// Uses:      result/risk-display.js (makeLevelBadge, makeReasonItems — the same look as the links)
import { makeLevelBadge, makeReasonItems } from "./risk-display.js";

export function showSenderCheck(sender) {
  const box = document.getElementById("sender-check");
  box.hidden = !sender;
  if (!sender) return;

  document.getElementById("sender-level").replaceChildren(makeLevelBadge(sender.level));
  const reasons = makeReasonItems(sender.reasons);
  reasons.id = "sender-reasons";
  document.getElementById("sender-reasons").replaceWith(reasons);

  // Only notes (weak), or nothing at all → also say that no warning signs were found.
  const hasWarnings = sender.reasons.some((reason) => reason.strength !== "weak");
  document.getElementById("sender-no-warnings").hidden = hasWarnings;
}
