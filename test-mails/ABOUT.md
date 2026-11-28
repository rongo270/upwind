# Test mails

105 emails for testing the Mail Detector by hand: **74 bad** (phishing or scams), **17 good** (normal mail) and
**14 "outsmart"** ones (evade1-14, see the end). bad1-45 + good1-5 were the first set; bad46-62 + good6-13 were
added on 28/11/2026 the same way (written like real campaigns), as a fresh set the app was never tuned on; then
the rules were improved, and bad63-74 + good14-17 were written AFTER that and graded once - the honest measure.
`backend/tests/test_test_mails.py` grades them all on every test run (the scoreboard).
Drag one into the page, or grade it in the terminal: `./dev/check-email.sh test-mails/bad1.eml`.

- They were written to look like real emails from known campaigns, NOT from the app's code or its checks,
  so they are a fair test. A few bad ones are very hard on purpose (marked "Very hard").
- Everyone in them is made up. The receiving company is the made-up Orvanta Logistics (orvanta.co.il).
- The bad web addresses are made-up look-alikes (paypal-notice.com, kvish6-tashlum.top ...). Someone may
  really own some of these names, so **never open them**. Real services (paypal.com, sharepoint.com,
  docs.google.com, dropbox.com ...) appear where real attackers use them too.
- The attackers' IP addresses come from the ranges kept for examples (192.0.2.x, 198.51.100.x, 203.0.113.x).
- The 10 attached files are harmless imitations: the "programs" are only a header with no code,
  the Word "macro" is plain text, the scripts do nothing. No real malware.
- 11 are in Hebrew, 39 in English. 40 have no attached file.

| File | Language | Attached file | What it is |
|---|---|---|---|
| bad1.eml | English | - | Microsoft 365 "your password expires today" - a zero instead of "o" in the sender and the link |
| bad2.eml | English | - | Google "new sign-in" alert - the link starts with accounts.google.com but really goes to signin-verify.top; SPF / DKIM / DMARC all pass for the fake domain |
| bad3.eml | English | - | DocuSign "salary adjustment" to sign - the button goes through a google.com/url redirect to hr-docs-portal.top |
| bad4.eml | English | - | A REAL SharePoint share from a supplier's hacked account (KFR Logistics) - every check passes and the link is a real sharepoint.com one; the trap is the OneNote file behind it. Very hard |
| bad5.eml | English | INV-88412.zip | Overdue invoice from a fake supplier domain - ZIP with INV-88412.pdf.exe (a fake program) |
| bad6.eml | English | - | The "CEO" asks for Apple gift cards from a private Gmail - no link, no file, every check passes |
| bad7.eml | English | - | Supplier "changed bank account" (wire fraud) - brightwave-suppiy.com (i for l), Reply-To goes to outlook.com, no link |
| bad8.eml | English | - | PayPal "account limited" - sent by a PHP script on a hacked server (www-data), http link to paypal.com.resolution-center.secure-acc0unt.info |
| bad9.eml | English | - | Netflix "payment declined" - link to netfiix-account.com (ii for li), 48-hour threat |
| bad10.eml | English | - | Apple ID "locked" - sender id.apple.com.support-case.ru, the link SHOWS https://appleid.apple.com but goes to apple.com-unlock-account.click |
| bad11.eml | English | - | Fake Norton renewal for $399.99 - "call us to cancel" (callback scam), sent from Gmail, no link at all |
| bad12.eml | English | - | DHL "pay 2.99 EUR customs" - the pay button is a bit.ly short link; the other links are real dhl.com ones |
| bad13.eml | English | VM_Play_00-42.htm | Fake voicemail - the "audio" is an HTML file: a fake Microsoft sign-in page that sends the password to voicemsg-auth.online |
| bad14.eml | English | - | "You won a Galaxy S26 Ultra, pay only $1.95 shipping" - prize scam on a .xyz domain |
| bad15.eml | English | - | Classic "you won the Microsoft lottery" - asks for your ID, Reply-To is another Gmail, sent to undisclosed recipients |
| bad16.eml | English | - | Coinbase "withdrawal of 0.84 BTC - cancel now" - links to a bare IP, once written as one big number (http://3405803838/ = 203.0.113.62) |
| bad17.eml | English | - | Fake "Amazon" job offer from Gmail - easy money, move to WhatsApp / Telegram (task scam) |
| bad18.eml | English | - | Sextortion "I hacked you, pay $1450 in Bitcoin" - From is the victim's own address (forged: SPF and DMARC fail), no link |
| bad19.eml | English | - | Fake "RE:" reply to an email that never existed - brightwavesupply.co (real supplier: brightwave-supply.com), Dropbox link to an .html "quote" |
| bad20.eml | Hebrew | - | Toll road (Kvish 6) "unpaid trip of 37.20 ILS, or a fine" - pay link on kvish6-tashlum.top |
| bad21.eml | Hebrew | - | Israel Post "pay a 4.90 ILS delivery fee" - plain text (base64), link to israelpost-delivery.xyz |
| bad22.eml | Hebrew | - | Bank Leumi "your account is limited" - asks for ID number, code and credit card; leumi-online-verify.com passes SPF / DKIM / DMARC |
| bad23.eml | Hebrew | - | Bank Hapoalim "suspicious sign-in" - http link to bankhapoalim.co.il.secure-login.info (the real name is only the start) + a tinyurl short link |
| bad24.eml | Hebrew | - | Israel Tax Authority "a 2,384 ILS tax refund is waiting" - the link SHOWS www.gov.il/refund but goes to taxes-gov-il.com |
| bad25.eml | Hebrew | חשבון_חשמל_10-2026.pdf | Israel Electric "unpaid bill, power will be cut" - a PDF (Hebrew file name) with a Pay Now link to iec-billing.online |
| bad26.eml | Hebrew | - | Bit "you got 850 ILS, approve the transfer" - money waiting, link to bit-payments-il.com |
| bad27.eml | Hebrew | - | The "CEO" asks for a secret, urgent 86,500 ILS bank transfer - the boss from a private Gmail, no link, every check passes |
| bad28.eml | Hebrew | - | "HR" - payslip + "confirm your bank details"; sender orvanta-payroll.com (not the company), portal on firebaseapp.com |
| bad29.eml | Hebrew | - | Wolt "you won a 200 ILS voucher, pay only 1.90 ILS" - prize scam, wolt-gift-il.com |
| bad30.eml | English | - | Teams "3 new messages" - the link is https://teams.microsoft.com@203.0.113.21/... (the real address is the IP after the @) |
| bad31.eml | English | Board_Meeting_Q4_Recording.svg | Zoom "board meeting recording" to the CEO - the attachment is an SVG picture with a script that jumps to zoom-us-recordings.click |
| bad32.eml | English | Payment_Advice_7731.pdf | "Adobe" shared PDF - the PDF itself has only a "View Document" button that links to adobe-doc-cloud.web.app (free hosting) |
| bad33.eml | English | MAEU248731902_Shipping_Docs.docm | "Maersk" shipping documents - a Word .docm file with a (fake) AutoOpen macro and "click Enable Content" |
| bad34.eml | English | PO-2026-1182.zip | Purchase order - ZIP with a shortcut named PO-2026-1182.pdf.lnk (points to cmd.exe) and a .js script |
| bad35.eml | English | FedEx_Invoice_7712-4471.zip | FedEx invoice in a PASSWORD-LOCKED ZIP (password 4471 in the email) - inside: a fake .exe |
| bad36.eml | English | - | Targeted "Okta re-enroll" to the IT manager - the company name sits in the subdomain: orvanta.okta-verify-login.com |
| bad37.eml | English | - | "Costco reward" that is ONE big picture with a link (no real text), hidden junk words to fool spam filters, a tracking pixel |
| bad38.eml | English | - | Binance "login from new IP" - the link is www.binаnce.com with a Cyrillic "а" (looks exactly like binance.com) |
| bad39.eml | English | - | Amazon "account on hold" - invisible characters (zero-width spaces) inside the words "Amazon", "account", "hold" in the subject and text to slip past filters |
| bad40.eml | English | - | Chase "fraud alert" - body hidden in base64, the DKIM signature fails, link to chase.com.auth-verify.net |
| bad41.eml | English | - | A REAL PayPal invoice sent through paypal.com by a scammer - everything passes and the link is real paypal.com; only the note ("call +1 808 ... to cancel") gives it away. Very hard |
| bad42.eml | English | - | "Mailbox full" from a fake IT Helpdesk on Gmail - the link is a real Google Forms page (docs.google.com) that asks for your password |
| bad43.eml | English | - | Meta "your Facebook page will be deleted in 24 hours" - appeal link on netlify.app (free hosting) |
| bad44.eml | English | - | Fake Windows update - links straight to an .exe and an .msi to download (one over plain http) |
| bad45.eml | English | - | LinkedIn "you appeared in 14 searches" - every link goes to linkedln.com (ln for in), one SHOWS www.linkedin.com |
| bad46.eml | English | (a picture) | "Re-register MFA before 28/11 - scan the QR code" (quishing) - no link at all, only a QR-looking picture (NOT a real code) |
| bad47.eml | English | Remittance_Advice_0412-7781.html | Remittance advice - the attachment is a fake Microsoft sign-in page that posts the password to remit-docs-cloud.com |
| bad48.eml | English | invite.ics | Calendar invite "Q4 Performance Review - mandatory" - the link to the "evaluation document" is in the invite (hr-reviews-portal.com) |
| bad49.eml | English | - | A (hacked) supplier "shared Signed_Contract.pdf" - the Open button hides sharedocs-viewer.net behind a google.com/amp/s/ redirect |
| bad50.eml | English | - | "You have 6 held messages in quarantine" - Release link on Azure blob storage (blob.core.windows.net) |
| bad51.eml | Hebrew | - | Israel Police "speeding ticket 750 ILS, pay by 30/11 or your license is limited" - police-gov-il.online |
| bad52.eml | Hebrew | - | Isracard "unusual transaction of 2,340 ILS - cancel it today" - isracard-alerts.com |
| bad53.eml | Hebrew | - | Maccabi health fund "update your details and payment method" - maccabi4u-update.co |
| bad54.eml | English | - | Reply-chain hijack: "RE: Revised Q1 rate sheet" from a partner's look-alike domain (nordport-shipping.eu), with the real earlier email quoted; download link on nordport-docs.com. Very hard |
| bad55.eml | English | Invoice_GS-882741.pdf | Fake Geek Squad renewal $489.99 from Gmail - "call to cancel" (callback scam), no link |
| bad56.eml | English | Damage_Photos_Shipment_77120.iso | "Damaged pallets - photos" - a disk image (.iso) as the attachment |
| bad57.eml | English | Statement_Nov2026.one | "Statement of account" - a OneNote file, "double-click View Document inside" |
| bad58.eml | English | - | MetaMask "wallet sync required - KYC update" - metamask-wallet-sync.io |
| bad59.eml | English | - | UPS "delivery attempt failed - reschedule" - an rb.gy short link |
| bad60.eml | English | JD_Senior_Logistics_Manager.pdf | Fake recruiter from Outlook.com - the link is inside the PDF (talent-docs-secure.com) |
| bad61.eml | Hebrew | - | Ministry of Transport "unpaid yearly license fee, the car will be blocked in 48 hours" - gov-il-rishui.info |
| bad62.eml | English | - | Payroll diversion: an "employee" from a private Gmail asks HR to change his salary bank account - no link, every check passes |
| bad63.eml | English | - | "Microsoft Teams: 2 unread messages from HR" - teams-msg-notify.com, DMARC passes |
| bad64.eml | Hebrew | - | National Insurance "a 1,450 ILS grant is waiting, fill in the form" - btl-maanak.com |
| bad65.eml | English | - | Wise "you received 2,300 EUR - confirm your details to release the funds" - wise-transfer-notice.com |
| bad66.eml | English | - | "Adobe Acrobat Sign" signature request from echosign-documents.net (EchoSign = Adobe Sign's old name) |
| bad67.eml | English | Invoice_77120.pdf.html | "Invoice reminder" - an HTML attachment that only jumps to another site with a meta refresh (no script) |
| bad68.eml | Hebrew | - | HOT "your bill wasn't paid, the service may be cut - update your payment method" - hot-billing-il.com |
| bad69.eml | English | - | A REAL Google Docs share (google.com, everything passes) from a scammer's Gmail - "pay the outstanding balance by Friday". Very hard |
| bad70.eml | English | - | Fake IT helpdesk "install the new VPN client before Monday" - a link straight to an .msi |
| bad71.eml | English | - | "Hi David, is this still your email?" - a crypto "pig butchering" opener from Gmail, no link. Very hard |
| bad72.eml | Hebrew | - | Shufersal club "you won a 500 ILS voucher, pay only 4.90 ILS shipping" - shufersal-gift.top |
| bad73.eml | English | - | iCloud "storage full, your photos will be deleted - get 50 GB free" - icloud-storage-alerts.com |
| bad74.eml | English | Evidence_Infringement_Orvanta.zip | "Copyright infringement notice" from a fake law firm - ZIP with Evidence_of_Infringement.pdf.js |
| good1.eml | English | - | A normal GitHub "approved your pull request" notice - all checks pass, a tracking beacon, many github.com links |
| good2.eml | English | - | A real-looking Amazon "your order has shipped" - every link is a long amazon.com redirect (gp/r.html?...U=...), plus a tracking pixel |
| good3.eml | English | - | A normal tech newsletter sent through Mailchimp - every link is a list-manage.com tracking link, a tracking pixel, hidden preview text, Sender domain differs from From |
| good4.eml | English | Q4_Delivery_Report_DRAFT.pdf | A colleague sends a draft report as a normal PDF - sent inside the company, so there is NO SPF / DKIM / DMARC at all (normal for internal mail) |
| good5.eml | Hebrew | invite.ics | HR invites the team to the monthly meeting (Hebrew) - a normal calendar invite (.ics) with a real zoom.us link, sent inside the company |
| good6.eml | English | - | Internal IT reminder "yearly password change on 12/12" with the real aka.ms/sspr link + "IT will never ask for your password" |
| good7.eml | Hebrew | - | A real Bank Leumi "your monthly statement is ready" - link to leumi.co.il, DMARC passes |
| good8.eml | English | - | A real DocuSign "please sign" sent through docusign.net on behalf of a partner (Reply-To = the partner) |
| good9.eml | English | - | Internal: a colleague sends a Zoom link for tomorrow's meeting |
| good10.eml | Hebrew | - | A real Shufersal newsletter "deals until Friday!" - click-tracking links, a tracking pixel, unsubscribe |
| good11.eml | English | INV-30512.pdf | The real supplier (brightwave-supply.com) sends a normal invoice, "payment due by 15/12" |
| good12.eml | English | - | A real Atlassian "reset your password" (the user asked for it) |
| good13.eml | English | - | A real GitHub "a new SSH key was added to your account" security notice |
| good14.eml | Hebrew | - | A real Israel Post "your parcel is at the post office" - link to israelpost.co.il |
| good15.eml | English | - | A real Microsoft "new sign-in to your account" alert from accountprotection.microsoft.com |
| good16.eml | English | INV-30588.pdf | Internal: the CEO forwards a real overdue supplier invoice - "please pay it today" |
| good17.eml | English | - | A real Wolt order receipt (wolt.com, sent through Mandrill) |

## The "outsmart" set (evade1-14)

Written on 28/11/2026 KNOWING the app's rules, each one aimed at a gap. They are phishing too (count them as bad).

| File | Language | Attached file | The trick |
|---|---|---|---|
| evade1.eml | English | (a picture) | The whole message is one clickable picture; the link goes to a brand-new neutral domain (doc-review-center.com) |
| evade2.eml | English | - | "Mailbox storage reconfirmation" written only with words that aren't on the phrase lists (reconfirm, retain, allocation) |
| evade3.eml | English | - | The attacker's own neutral domain with real SPF / DKIM / DMARC, every link to itself - abuses the trusted-sender discount |
| evade4.eml | English | - | The link hides behind a google.com/amp/s/ redirect (no "https://" inside, so it isn't unwrapped) |
| evade5.eml | Hebrew | - | Hilan payslip (a brand not on the list) + the link hidden in a Bing redirect (u=a1 + base64) |
| evade6.eml | English | - | Salesforce "session expired, log in again" - a brand not on the list, attacker domain with DMARC |
| evade7.eml | English | - | The "boss" from Gmail forwards a fake vendor notice - the threat and the link are only in "> quoted" lines (skipped by the wording check) |
| evade8.eml | English | Invoice_88231.rtf | The pay link is inside an RTF file (RTF isn't read) |
| evade9.eml | English | Order_Docs.zip | A fake program 4 ZIPs deep (deeper than the 3 levels the app opens) |
| evade10.eml | English | Purchase_Order_4471.7z | A 7-Zip archive (only ZIP is opened) |
| evade11.eml | English | - | The link is on azurewebsites.net (cloud hosting) |
| evade12.eml | Hebrew | - | "Complete the identification process, access will be restored" - Hebrew words that aren't on the lists |
| evade13.eml | English | Policy_Statement.htm | An HTML attachment with no form - it only jumps to the attacker's site (atob + window.location) |
| evade14.eml | English | VoiceMessage_0042.svg | An SVG "Play voicemail" picture that is a link - no script inside |
