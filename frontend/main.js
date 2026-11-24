// Starts the page. Each line turns on one part of the page —
// the folder in the import path tells you where that part's code lives.
import { setupLanguageSwitch } from "./language/language-switch.js";
import { setupTabs } from "./email-input/tabs.js";
import { setupFilePicker } from "./email-input/file-picker.js";
import { setupScanButton } from "./scan/scan-button.js";

setupLanguageSwitch();
setupTabs();
setupFilePicker();
setupScanButton();
