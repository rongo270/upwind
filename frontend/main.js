// Starts the page. Each line turns on one part of the page —
// the folder in the import path tells you where that part's code lives.
import { setupLanguageSwitch } from "./language/language-switch.js";
import { setupTabs } from "./tabs/tabs.js";
import { setupFilePicker } from "./email-input/file-picker.js";
import { setupScanButton } from "./scan/scan-button.js";
import { setupScanMode } from "./scan/scan-mode.js";
import { setupHeadersTab } from "./result/headers-tab.js";

setupLanguageSwitch();
setupTabs("input-tabs");   // Upload file / Paste text
setupFilePicker();
setupScanButton();
setupScanMode();           // "Scan another email"
setupTabs("result-tabs");  // Headers / Content / Files / Raw
setupHeadersTab();
