/* GLOSSARY ON THE PAGE: gives every <span class="term" data-term="ec2"> its meaning (shown when you point at
   it or tab to it), and fills the "מושגים" list on the home page (<div id="glossary">).
   Called by: OPEN ME.html and every page in chapters/ (<script> at the end of <body>, after terms.js)
   Uses:      terms.js (window.JOURNEY_TERMS), journey.css (.term, .glossary) */

(function () {
  function addTips(terms) {
    document.querySelectorAll(".term[data-term]").forEach(function (word) {
      var term = terms[word.dataset.term];
      if (!term) return;
      word.dataset.tip = term.text;
      word.tabIndex = 0;
      word.setAttribute("aria-label", word.textContent + ": " + term.text);
    });
  }

  function fillGlossaryList(terms) {
    var list = document.getElementById("glossary");
    if (!list) return;
    Object.keys(terms).forEach(function (key) {
      var item = document.createElement("div");
      var name = document.createElement("b");
      name.textContent = terms[key].name;
      var meaning = document.createElement("p");
      meaning.textContent = terms[key].text;
      item.append(name, meaning);
      list.appendChild(item);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var terms = window.JOURNEY_TERMS || {};
    addTips(terms);
    fillGlossaryList(terms);
  });
})();
