/* THE SCORE CALCULATOR (chapter 3): the reader picks a level for each of the 4 parts and sees how the score
   is built - the same rules as the app (backend/verdict/grade_rules.py + stories.py):
     each part takes its share of what is LEFT up to 100 · +10 for every combination, at most +20 ·
     rounded, never above 100 · 80+ / 50+ / 25+ / below.
   A combination: wording (Medium+) + links (Medium+) · files (Medium+) + (wording or sender) · sender + wording.
   Called by: OPEN ME.html + chapters/05-file-score.html (<div class="score-calculator"> with 4 <select data-part>)
   Uses:      journey.css (.calc-parts, .calc-steps, .score-bar, .part-*) */

(function () {
  var PART_NAMES = { sender: "שולח", wording: "ניסוח", links: "לינקים", files: "קבצים" };
  var ORDER = ["sender", "wording", "links", "files"];
  var BONUS_EACH = 10;
  var BONUS_MOST = 20;

  function readShares(calculator) {
    var shares = {};
    calculator.querySelectorAll("select[data-part]").forEach(function (select) {
      shares[select.dataset.part] = Number(select.value);
    });
    return shares;
  }

  function countCombinations(shares) {
    function suspicious(part) { return shares[part] >= 30; }
    var count = 0;
    if (suspicious("wording") && suspicious("links")) count += 1;
    if (suspicious("files") && (suspicious("wording") || suspicious("sender"))) count += 1;
    if (suspicious("sender") && suspicious("wording")) count += 1;
    return count;
  }

  function levelWord(score) {
    if (score >= 80) return { word: "מאוד מסוכן", pill: "veryhigh" };
    if (score >= 50) return { word: "מסוכן", pill: "high" };
    if (score >= 25) return { word: "בינוני", pill: "medium" };
    return { word: "נמוך", pill: "low" };
  }

  function addStep(list, partClass, text, points) {
    var item = document.createElement("li");
    item.className = partClass;
    var dot = document.createElement("span");
    dot.className = "dot";
    var words = document.createElement("span");
    words.textContent = text;
    var number = document.createElement("span");
    number.className = "points";
    number.textContent = points;
    item.append(dot, words, number);
    list.appendChild(item);
  }

  function addBarPiece(bar, partClass, points) {
    if (points <= 0) return;
    var piece = document.createElement("div");
    piece.className = partClass;
    piece.style.width = points + "%";
    piece.textContent = points >= 5 ? points : "";
    bar.appendChild(piece);
  }

  function recalculate(calculator) {
    var shares = readShares(calculator);
    var steps = calculator.querySelector(".calc-steps");
    var bar = calculator.querySelector(".score-bar");
    steps.textContent = "";
    bar.textContent = "";

    var left = 100;
    var exact = 0;
    var pieces = [];
    ORDER.forEach(function (part) {
      var share = shares[part];
      if (!share) return;
      var takes = left * share / 100;
      addStep(steps, "part-" + part, PART_NAMES[part] + ": " + share + "% מתוך " + Math.round(left) + " שנשארו", "+" + Math.round(takes));
      pieces.push({ part: part, points: takes });
      exact += takes;
      left -= takes;
    });

    var combinations = countCombinations(shares);
    var bonus = Math.min(BONUS_EACH * combinations, BONUS_MOST);
    if (combinations) {
      addStep(steps, "part-bonus", "שילוב: " + combinations + " × 10 (עד 20)", "+" + bonus);
    }
    if (!pieces.length) addStep(steps, "", "אין חשד בשום חלק", "0");

    var score = Math.min(100, Math.round(exact) + bonus);
    pieces.forEach(function (piece) { addBarPiece(bar, "part-" + piece.part, Math.round(piece.points)); });
    addBarPiece(bar, "part-bonus", Math.min(bonus, 100 - Math.round(exact)));

    var level = levelWord(score);
    calculator.querySelector(".calc-score").textContent = score;
    var pill = calculator.querySelector(".calc-level");
    pill.textContent = level.word;
    pill.className = "pill calc-level " + level.pill;
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".score-calculator").forEach(function (calculator) {
      calculator.addEventListener("change", function () { recalculate(calculator); });
      recalculate(calculator);
    });
  });
})();
