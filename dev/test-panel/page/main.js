// main.js - the test panel's table of contents: turns on each part of the page.
// Called by: index.html · Uses: target-switch.js, tool-cards.js, run-controls.js, live-output.js

import { setupTargetSwitch } from "./target-switch.js";
import { setupToolCards } from "./tool-cards.js";
import { setupRunControls } from "./run-controls.js";
import { startWatchingOutput } from "./live-output.js";

setupTargetSwitch();   // → target-switch.js: Our AWS site / This Mac
setupToolCards();      // → tool-cards.js: the Run buttons
setupRunControls();    // → run-controls.js: Stop + Start the break
startWatchingOutput(); // → live-output.js: the output, live
