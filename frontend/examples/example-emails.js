// THE LIST of example emails the "Try an example" window offers - so a visitor can try the app without an
// email of their own. 20 realistic made-up emails copied from test-mails/ (15 phishing, 5 normal - mixed on
// purpose, and the file names don't tell which is which). Each: its file in examples/emails/, its title
// (a key in language/texts.js), its language, and whether it carries an attached file.
// To add one: copy the .eml into examples/emails/, add a line here + its title in texts.js (English + Hebrew);
// backend/tests/test_examples.py checks the list, the files, the titles and that each one is graded as expected.
//
// Called by: examples/examples-window.js
export const EXAMPLE_EMAILS = [
  { file: "microsoft-365-password.eml", titleKey: "exampleMicrosoftPassword", language: "en", hasFile: false },
  { file: "amazon-shipped.eml", titleKey: "exampleAmazonShipped", language: "en", hasFile: false },
  { file: "kvish6-trip.eml", titleKey: "exampleKvish6Trip", language: "he", hasFile: false },
  { file: "overdue-invoice.eml", titleKey: "exampleOverdueInvoice", language: "en", hasFile: true },
  { file: "leumi-statement.eml", titleKey: "exampleLeumiStatement", language: "he", hasFile: false },
  { file: "apple-id.eml", titleKey: "exampleAppleId", language: "en", hasFile: false },
  { file: "voicemail.eml", titleKey: "exampleVoicemail", language: "en", hasFile: true },
  { file: "microsoft-sign-in-alert.eml", titleKey: "exampleMicrosoftSignIn", language: "en", hasFile: false },
  { file: "leumi-account.eml", titleKey: "exampleLeumiAccount", language: "he", hasFile: false },
  { file: "binance-login.eml", titleKey: "exampleBinanceLogin", language: "en", hasFile: false },
  { file: "supplier-invoice.eml", titleKey: "exampleSupplierInvoice", language: "en", hasFile: true },
  { file: "supplier-bank-details.eml", titleKey: "exampleSupplierBank", language: "en", hasFile: false },
  { file: "israel-post-parcel.eml", titleKey: "exampleIsraelPost", language: "he", hasFile: false },
  { file: "zoom-recording.eml", titleKey: "exampleZoomRecording", language: "en", hasFile: true },
  { file: "tax-refund.eml", titleKey: "exampleTaxRefund", language: "he", hasFile: false },
  { file: "coinbase-withdrawal.eml", titleKey: "exampleCoinbase", language: "en", hasFile: false },
  { file: "shipping-documents.eml", titleKey: "exampleShippingDocuments", language: "en", hasFile: true },
  { file: "shufersal-voucher.eml", titleKey: "exampleShufersalVoucher", language: "he", hasFile: false },
  { file: "dhl-customs.eml", titleKey: "exampleDhlCustoms", language: "en", hasFile: false },
  { file: "okta-re-enroll.eml", titleKey: "exampleOkta", language: "en", hasFile: false },
];
