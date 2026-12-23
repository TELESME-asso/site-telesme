/* Page Se former : filtre par région et par mot. La liste vient de formations.json, écrite dans la page par outils/seo.py. */
(function () {
  "use strict";
  var f = document.getElementById("form-filtre"), r = document.getElementById("ff-r"), q = document.getElementById("ff-q"), n = document.getElementById("ff-n");
  var li = [].slice.call(document.querySelectorAll("#formations li[data-r]")), blocs = [].slice.call(document.querySelectorAll("#formations details"));
  var norm = function (s) { return s.toLowerCase().replace(/œ/g, "oe").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim(); };
  var reg = {}; li.forEach(function (x) { x.dataset.r.split("|").forEach(function (v) { if (v) reg[v] = 1; }); x._t = " " + norm(x.textContent + " " + x.dataset.r); });
  Object.keys(reg).sort(function (a, b) { return a.localeCompare(b, "fr"); }).forEach(function (v) { r.add(new Option(v, v)); });
  f.hidden = false;
  f.addEventListener("submit", function (e) { e.preventDefault(); });
  function filtre() {
    var mots = norm(q.value).split(" ").filter(Boolean), actif = !!(r.value || mots.length), k = 0;
    li.forEach(function (x) {
      var ok = (!r.value || !x.dataset.r || x.dataset.r.split("|").indexOf(r.value) >= 0) && mots.every(function (m) { return x._t.indexOf(" " + m) >= 0; });
      x.hidden = !ok; if (ok) k++;
    });
    blocs.forEach(function (d) { var v = d.querySelectorAll("li[data-r]:not([hidden])").length; d.hidden = !v; d.open = actif && v > 0; });
    n.textContent = !actif ? "" : k ? k + (k > 1 ? " formations trouvées" : " formation trouvée") : "Aucune formation trouvée. Essayez une autre région ou un autre mot.";
  }
  r.addEventListener("change", filtre); q.addEventListener("input", filtre);
  addEventListener("hashchange", function () { if (/^#d-/.test(location.hash)) { r.value = ""; q.value = ""; filtre(); window.telesmeOuvrir && window.telesmeOuvrir(location.hash); } });
})();
