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
    warnTooManyLinks: "This email has too many links — only the first 1,000 are shown.",
    warnUnknown: "Something in this email looks unusual.",

    // Result tabs
    tabHeaders: "Headers",
    tabContent: "Content",
    tabLinks: "Links",
    tabFiles: "Files",
    tabRaw: "Raw",

    // Links tab (result/links-tab.js)
    linksSafetyNote: "Links are shown as text only, so they can't be opened by mistake.",
    noLinks: "No links were found in this email.",
    linkWritten: "Written:",
    linkGoesTo: "Really goes to:",
    linkShownAs: "Text on the link:",
    linkInsideOf: "Hidden inside:",
    linkFoundIn: "Found in:",
    linkInFile: "in file {name}",
    whereText: "message text",
    whereHtmlLink: "HTML link or button",
    whereHtmlForm: "form (sends what you type)",
    whereHtmlImage: "image",
    whereHtmlFrame: "embedded frame",
    whereHtmlScript: "script / code",
    whereHtmlRedirect: "automatic redirect",
    whereHtmlStyle: "style (CSS)",
    whereHtmlComment: "hidden HTML comment",
    whereHtmlOther: "other HTML",
    whereHeader: "header",
    noteNoScheme: "written without http://",
    noteIpAddress: "IP address instead of a name",
    noteIpv6: "IPv6 address",
    noteIpTrick: "IP written in a disguised form",
    noteOtherAlphabet: "letters from another alphabet",
    noteDisguisedHost: "site name written in a disguised way",
    noteAtSign: "has @ — the part before it is not the real site",
    noteHiddenCharacters: "had invisible characters inside",
    noteDefanged: "written broken on purpose (hxxp, [.])",
    noteWrapper: "hides another link inside",
    noteHiddenInside: "was hidden inside another link",
    noteTextShowsOtherSite: "its text shows a different site",
    noteJavascript: "runs code (javascript:)",
    noteDataLink: "holds a whole page inside the link (data:)",
    noteEmail: "email address (mailto:)",
    notePhone: "phone number (tel:)",
    noteTrackingPixel: "tracking pixel — tells the sender you opened the email",
    noteOther: "unusual",
    linkNotes: "Notes:",

    // Copy / Download buttons (tab-actions/)
    copy: "Copy",
    download: "Download",
    copied: "Copied ✓",
    copyFailed: "Couldn't copy",
    copySafe: "Copy safe",
    copyExact: "Copy exact",

    // "As the reader sees it" window (reader-view/)
    openReaderView: "Show as the reader sees it",
    readerTitle: "As the reader sees it",
    readerNote: "Pictures from the internet are blocked and links can't be opened. Hover over a link to see where it really goes — click it to copy it.",
    readerShowMarkers: "Show link markers",
    readerNoLinks: "No links in the message",
    readerOneLink: "1 link in the message",
    readerLinkCount: "{count} links in the message",
    readerOneWarning: "1 with a warning",
    readerWarnings: "{count} with warnings",
    close: "Close",
    readerFrameTitle: "The email, shown safely",
    readerImageBlocked: "Picture from the internet — not loaded",
    readerTrackingPixel: "tracking pixel",
    readerOnePixel: "1 tracking pixel",
    readerPixels: "{count} tracking pixels",
    pictureLoadsFrom: "Would load from:",
    readerNoMessage: "This email has no message to show.",
    readerAttachments: "Attachments:",
    hoverNoAddress: "This link has no real address — it doesn't lead anywhere.",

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
    warnTooManyLinks: "יש במייל יותר מדי קישורים — מוצגים רק 1,000 הראשונים.",
    warnUnknown: "משהו במייל הזה נראה חריג.",

    // Result tabs
    tabHeaders: "כותרות",
    tabContent: "תוכן",
    tabLinks: "קישורים",
    tabFiles: "קבצים",
    tabRaw: "גולמי",

    // Links tab (result/links-tab.js)
    // ⁦ … ⁩ keep English bits like "http://" the right way round inside Hebrew.
    linksSafetyNote: "הקישורים מוצגים כטקסט בלבד, כדי שלא ייפתחו בטעות.",
    noLinks: "לא נמצאו קישורים במייל הזה.",
    linkWritten: "כפי שנכתב:",
    linkGoesTo: "מוביל בפועל אל:",
    linkShownAs: "הטקסט על הקישור:",
    linkInsideOf: "הוסתר בתוך:",
    linkFoundIn: "נמצא ב:",
    linkInFile: "בקובץ {name}",
    whereText: "טקסט ההודעה",
    whereHtmlLink: "קישור או כפתור HTML",
    whereHtmlForm: "טופס (שולח את מה שמקלידים)",
    whereHtmlImage: "תמונה",
    whereHtmlFrame: "מסגרת מוטמעת",
    whereHtmlScript: "סקריפט / קוד",
    whereHtmlRedirect: "הפניה אוטומטית",
    whereHtmlStyle: "עיצוב (CSS)",
    whereHtmlComment: "הערת HTML מוסתרת",
    whereHtmlOther: "HTML אחר",
    whereHeader: "כותרת",
    noteNoScheme: "נכתב בלי ⁦http://⁩",
    noteIpAddress: "כתובת IP במקום שם",
    noteIpv6: "כתובת IPv6",
    noteIpTrick: "כתובת IP שכתובה בצורה מוסווית",
    noteOtherAlphabet: "אותיות מאלפבית אחר",
    noteDisguisedHost: "שם האתר כתוב בצורה מוסווית",
    noteAtSign: "יש בו @ — מה שלפניו הוא לא האתר האמיתי",
    noteHiddenCharacters: "היו בו תווים בלתי נראים",
    noteDefanged: "נכתב שבור בכוונה (⁦hxxp, [.]⁩)",
    noteWrapper: "מסתיר קישור אחר בתוכו",
    noteHiddenInside: "הוסתר בתוך קישור אחר",
    noteTextShowsOtherSite: "הטקסט שלו מראה אתר אחר",
    noteJavascript: "מריץ קוד (⁦javascript:⁩)",
    noteDataLink: "מכיל עמוד שלם בתוך הקישור (⁦data:⁩)",
    noteEmail: "כתובת מייל (⁦mailto:⁩)",
    notePhone: "מספר טלפון (⁦tel:⁩)",
    noteTrackingPixel: "פיקסל מעקב — מודיע לשולח שפתחת את המייל",
    noteOther: "חריג",
    linkNotes: "הערות:",

    // Copy / Download buttons (tab-actions/)
    copy: "העתקה",
    download: "הורדה",
    copied: "הועתק ✓",
    copyFailed: "ההעתקה נכשלה",
    copySafe: "העתקה בטוחה",
    copyExact: "העתקה מדויקת",

    // "As the reader sees it" window (reader-view/)
    openReaderView: "הצגה כפי שהקורא רואה",
    readerTitle: "כפי שהקורא רואה את המייל",
    readerNote: "תמונות מהאינטרנט חסומות והקישורים לא נפתחים. העבירו את העכבר על קישור כדי לראות לאן הוא באמת מוביל — לחצו עליו כדי להעתיק אותו.",
    readerShowMarkers: "הצגת סימוני קישורים",
    readerNoLinks: "אין קישורים בהודעה",
    readerOneLink: "קישור אחד בהודעה",
    readerLinkCount: "{count} קישורים בהודעה",
    readerOneWarning: "אחד עם אזהרה",
    readerWarnings: "{count} עם אזהרות",
    close: "סגירה",
    readerFrameTitle: "המייל, מוצג בצורה בטוחה",
    readerImageBlocked: "תמונה מהאינטרנט — לא נטענה",
    readerTrackingPixel: "פיקסל מעקב",
    readerOnePixel: "פיקסל מעקב אחד",
    readerPixels: "{count} פיקסלי מעקב",
    pictureLoadsFrom: "הייתה נטענת מ:",
    readerNoMessage: "אין במייל הזה הודעה להצגה.",
    readerAttachments: "קבצים מצורפים:",
    hoverNoAddress: "לקישור הזה אין כתובת אמיתית — הוא לא מוביל לשום מקום.",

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
