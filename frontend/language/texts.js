// Every piece of text on the page, in English and Hebrew.
// To add text: add the same key to BOTH "en" and "he", then use it in index.html
// with data-i18n="key" (or from code with setTranslatedText in translate.js).
// {name}, {count}, {size} … are blanks that the code fills in.
// ‎ is an invisible mark that keeps ".txt" / ".eml" the right way round inside Hebrew.

export const TEXTS = {
  en: {
    appName: "Mail Detector", // the heading and the browser tab name
    switchLabel: "Switch to Hebrew",

    // Email input (email-input/)
    tabUpload: "Upload file",
    tabPaste: "Paste text",
    dropHint: "Drop a .txt or .eml file here",
    or: "or",
    chooseFile: "Choose file",
    noFileChosen: "No file chosen",
    chosenFile: "Chosen: {name}",
    pastePlaceholder: "Paste the full email here, including sender, recipient and subject…",
    errorWrongType: "Only .txt and .eml files can be used.",

    // Scan (scan/)
    scan: "Scan",
    scanning: "Scanning…",
    scanAnother: "Scan another email",

    // Result — info line and errors (result/show-result.js, api/parse-email.js)
    resultFile: "File: {name} · {size}",
    resultPasted: "Pasted email ({count} characters)",
    errorNoFile: "Choose a .txt or .eml file first.",
    errorEmptyPaste: "Paste an email first.",
    errorReadFile: "Couldn't read this file. Try choosing it again.",
    errorEmptyFile: "This file is empty.",
    errorTooBig: "This email is bigger than {limit}.",
    errorTooComplex: "This email is too complex to read safely.",
    errorCannotParse: "Couldn't read this email.",
    errorServer: "Can't reach the server. Is it running?",

    // Result — reading warnings (result/warnings-list.js)
    warnNoHeaders: "No email headers were found, so the whole text is treated as the message.",
    warnTooManyParts: "This email has too many parts — only the first ones were read.",
    warnTooDeep: "Some parts were nested too deeply and were skipped.",
    warnTooManyHeaders: "This email has too many headers — only the first ones are shown.",
    warnBadCharset: "Some text used an unknown or wrong character set, so a few letters may look wrong.",
    warnBrokenStructure: "Parts of this email are badly built. It was read anyway.",
    warnUnknown: "Something in this email looks unusual.",

    // Result tabs
    tabHeaders: "Headers",
    tabContent: "Content",
    tabFiles: "Files",
    tabRaw: "Raw",

    // Headers tab (result/headers-tab.js)
    authTitle: "Sender checks:",
    authNotFound: "not found",
    hFrom: "From",
    hReplyTo: "Reply-To",
    hReturnPath: "Return-Path",
    hSender: "Sender",
    hTo: "To",
    hCc: "Cc",
    hSubject: "Subject",
    hDate: "Date",
    noMainHeaders: "This email has none of the usual headers.",
    showAllHeaders: "Show all headers ({count})",
    hideAllHeaders: "Hide all headers",

    // Content tab (result/content-tab.js)
    contentFromHtml: "This email has no plain-text version, so this text was made from its HTML. Where a link really goes is shown in [brackets].",
    contentNone: "This email has no message text.",
    contentCut: "Long message — showing the first {limit}.",

    // Files tab (result/files-tab.js)
    noFiles: "This email has no files.",
    fileInline: "Shown inside the message (e.g. a logo)",
    fileEmail: "An attached email — subject: {subject}",

    // Raw tab (result/raw-tab.js)
    rawCut: "Big email — showing the first {shown} of {total}.",
  },

  he: {
    appName: "גלאי מיילים",
    switchLabel: "החלפה לאנגלית",

    // Email input (email-input/)
    tabUpload: "העלאת קובץ",
    tabPaste: "הדבקת טקסט",
    dropHint: "גררו לכאן קובץ ‎.txt או ‎.eml",
    or: "או",
    chooseFile: "בחירת קובץ",
    noFileChosen: "לא נבחר קובץ",
    chosenFile: "נבחר: {name}",
    pastePlaceholder: "הדביקו כאן את המייל המלא, כולל השולח, הנמען והנושא…",
    errorWrongType: "אפשר להשתמש רק בקבצי ‎.txt או ‎.eml.",

    // Scan (scan/)
    scan: "סריקה",
    scanning: "סורק…",
    scanAnother: "סריקת מייל נוסף",

    // Result — info line and errors (result/show-result.js, api/parse-email.js)
    resultFile: "קובץ: {name} · {size}",
    resultPasted: "מייל מודבק ({count} תווים)",
    errorNoFile: "קודם בחרו קובץ ‎.txt או ‎.eml.",
    errorEmptyPaste: "קודם הדביקו מייל.",
    errorReadFile: "לא הצלחנו לקרוא את הקובץ. נסו לבחור אותו שוב.",
    errorEmptyFile: "הקובץ ריק.",
    errorTooBig: "המייל הזה גדול מ־{limit}.",
    errorTooComplex: "המייל הזה מורכב מדי לקריאה בטוחה.",
    errorCannotParse: "לא הצלחנו לקרוא את המייל הזה.",
    errorServer: "אין חיבור לשרת. האם הוא פועל?",

    // Result — reading warnings (result/warnings-list.js)
    warnNoHeaders: "לא נמצאו כותרות מייל, ולכן כל הטקסט מטופל כגוף ההודעה.",
    warnTooManyParts: "יש במייל יותר מדי חלקים — נקראו רק הראשונים.",
    warnTooDeep: "כמה חלקים היו מקוננים עמוק מדי ודולגו.",
    warnTooManyHeaders: "יש במייל יותר מדי כותרות — מוצגות רק הראשונות.",
    warnBadCharset: "חלק מהטקסט השתמש בקידוד תווים לא מוכר או שגוי, ולכן ייתכן שכמה אותיות ייראו לא נכון.",
    warnBrokenStructure: "חלקים מהמייל בנויים לא תקין. הוא נקרא בכל זאת.",
    warnUnknown: "משהו במייל הזה נראה חריג.",

    // Result tabs
    tabHeaders: "כותרות",
    tabContent: "תוכן",
    tabFiles: "קבצים",
    tabRaw: "גולמי",

    // Headers tab (result/headers-tab.js)
    authTitle: "בדיקות שולח:",
    authNotFound: "לא נמצא",
    hFrom: "מאת",
    hReplyTo: "תשובה אל",
    hReturnPath: "כתובת החזרה",
    hSender: "נשלח ע״י",
    hTo: "אל",
    hCc: "עותק",
    hSubject: "נושא",
    hDate: "תאריך",
    noMainHeaders: "במייל הזה אין את הכותרות הרגילות.",
    showAllHeaders: "הצגת כל הכותרות ({count})",
    hideAllHeaders: "הסתרת כל הכותרות",

    // Content tab (result/content-tab.js)
    contentFromHtml: "למייל הזה אין גרסת טקסט רגיל, ולכן הטקסט נוצר מגרסת ה-HTML שלו. לאן קישור באמת מוביל מוצג [בסוגריים].",
    contentNone: "במייל הזה אין טקסט הודעה.",
    contentCut: "הודעה ארוכה — מוצגים {limit} הראשונים.",

    // Files tab (result/files-tab.js)
    noFiles: "במייל הזה אין קבצים.",
    fileInline: "מוצג בתוך ההודעה (למשל לוגו)",
    fileEmail: "מייל מצורף — נושא: {subject}",

    // Raw tab (result/raw-tab.js)
    rawCut: "מייל גדול — מוצגים {shown} הראשונים מתוך {total}.",
  },
};
