// Tells the activity log when someone copies a HIGH-RISK link WITHOUT the safe [.] form ("Copy exact").
// That's a real warning sign - the link may be opened next. Lower-risk links aren't reported.
// Only the link's number and level are sent - never the link itself.
//
// Called by: result/link-copy-buttons.js (after "Copy exact" worked)
// Uses:      api/activity-api.js, result/current-result.js, result/risk-display.js
import { reportAction } from "../api/activity-api.js";
import { getCurrentResult } from "../result/current-result.js";
import { isAtLeast, levelOf } from "../result/risk-display.js";

export function reportIfRiskyCopy(link) {
  const level = levelOf(link);
  if (!isAtLeast(level, "high")) return;

  const email = getCurrentResult()?.email;
  const index = email ? email.links.indexOf(link) : -1;
  if (index < 0) return;

  reportAction({  // → api/activity-api.js
    action: "exactLinkCopied",
    emailId: email.savedId ?? null,
    linkNumber: index + 1,  // the same number as in the Links tab
    linkLevel: level,
  });
}
