/* TELESME : recherche dans le site et volets à ouvrir.
   L'index recherche.json est écrit par outils/seo.py et n'est chargé qu'à l'ouverture de la recherche.
   La recherche se fait dans le navigateur : rien n'est envoyé. */
(function () {
  "use strict";
  // ---- Volets : un lien vers un volet (ou vers une fiche dedans) l'ouvre
  function ouvrir(h) {
    var c = null; try { c = h && document.getElementById(decodeURIComponent(h.slice(1))); } catch (e) {}
    if (!c) return;
    var d = c.closest("details"), n = 0;
    while (d) { if (!d.open) { d.open = true; n++; } d = d.parentElement && d.parentElement.closest("details"); }
    if (n || h !== ouvrir.vu) requestAnimationFrame(function () { c.scrollIntoView(); });
    ouvrir.vu = h;
    if (c.classList.contains("card")) { c.classList.add("trouve"); setTimeout(function () { c.classList.remove("trouve"); }, 2600); }
  }
  window.telesmeOuvrir = ouvrir;
  if (location.hash) ouvrir(location.hash);
  addEventListener("hashchange", function () { ouvrir(location.hash); });
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (a && a.getAttribute("href") === location.hash) ouvrir(location.hash);
  });
  var fermes = [];
  addEventListener("beforeprint", function () { fermes = [].slice.call(document.querySelectorAll("details:not([open])")); fermes.forEach(function (d) { d.open = true; }); });
  addEventListener("afterprint", function () { fermes.forEach(function (d) { d.open = false; }); });

  // ---- Recherche
  var dlg = document.createElement("dialog");
  if (!dlg.showModal) return;
  dlg.className = "rech"; dlg.setAttribute("aria-label", "Rechercher dans le site");
  dlg.innerHTML = '<form class="rech-barre" role="search"><label class="sr" for="rech-q">Que cherchez-vous ?</label>' +
    '<input id="rech-q" type="search" placeholder="Que cherchez-vous ?" autocomplete="off" enterkeyhint="search"><button type="button" class="rech-x" aria-label="Fermer la recherche">×</button></form>' +
    '<p class="sr" id="rech-n" role="status"></p><div class="rech-res"></div>';
  document.body.appendChild(dlg);
  var q = dlg.querySelector("input"), res = dlg.querySelector(".rech-res"), stat = dlg.querySelector("#rech-n"), idx = null, charge = null;
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var norm = function (s) { return s.toLowerCase().replace(/œ/g, "oe").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim(); };
  var VIDES = " le la les l un une des de du d et ou a au aux en pour par sur dans avec mon ma mes son sa ses je j ai est qui que qu quoi comment ce cette ne pas plus suis trouver chercher ".split(" ");
  // Mots de tous les jours vers les mots du site
  var SYN = { argent: ["financ", "aide"], allocation: ["ajap", "ajpa", "apa"], rtt: ["don de jours"], charcot: ["sla"], sla: ["charcot"], conjoint: ["veu"], mari: ["conjoint", "veu"], femme: ["conjoint", "veu"], veuf: ["veu"], veuve: ["veu"], deces: ["deuil", "mort"], decede: ["deuil"], obseques: ["deuil"], vacance: ["repit"], fatigue: ["repit", "aidant"], epuise: ["repit", "epuisement"], souffler: ["repit"], repos: ["repit"], bebe: ["tout petit", "naissance"], arret: ["conge"], travail: ["conge"], maison: ["domicile"], domicile: ["maison"], retraite: ["ehpad"], idel: ["infirmier"], euthanasie: ["aide a mourir"], cancer: ["ligue contre"], morphine: ["opioide", "douleur"], opioide: ["morphine"], psy: ["psycholog"], psychologue: ["psycholog"], telephone: ["ligne", "ecoute"], numero: ["ligne", "ecoute"], don: ["soutenir"], formation: ["du ", "diu", "former"], diplome: ["du ", "diu", "capacite", "master"],  adherer: ["adhesion"], volontaire: ["benevol"], testament: ["directives anticipees"], hopital: ["structure"], langue: ["tradu"], etranger: ["tradu"], traduction: ["tradu"], webinaire: ["webinaire"], jeune: ["jeunes"], memoire: ["alzheimer"], tremblement: ["parkinson"] };
  var IDEES = ["Deuil", "Répit", "Directives anticipées", "Alzheimer", "Congé aidant", "Douleur", "EHPAD"];

  // retire les marques de pluriel et de féminin : « épuisées » trouve « épuisement »
  function racine(m) { return m.length > 5 ? m.replace(/(ees|es|ee|s|x|e)$/, "") : m.length > 4 ? m.replace(/[sx]$/, "") : m; }
  var SYNR = {}; Object.keys(SYN).forEach(function (k) { SYNR[racine(k)] = SYN[k]; });
  function note(it, mot) { // début de mot dans le titre, puis dans le texte
    var t = " " + it.nt, x = " " + it.nx;
    if (t.indexOf(" " + mot + " ") >= 0 || t.slice(-mot.length - 1) === " " + mot) return 12;
    if (t.indexOf(" " + mot) >= 0) return 9;
    if (mot.length > 2 && x.indexOf(" " + mot) >= 0) return 3;
    return 0;
  }
  function cherche(s) {
    var mots = norm(s).split(" ").filter(function (m) { return m && VIDES.indexOf(m) < 0; }).map(racine);
    if (!mots.length) return [];
    var tous = idx.map(function (it) {
      var n = 0, ok = 0;
      mots.forEach(function (m) {
        var p = note(it, m);
        (SYNR[m] || []).forEach(function (y) { p = Math.max(p, note(it, y) * 0.8); });
        if (p) { ok++; n += p; }
      });
      return { it: it, n: n + (it.p || 0), ok: ok };
    }).filter(function (r) { return r.ok; });
    var plein = tous.filter(function (r) { return r.ok === mots.length; });
    return (plein.length ? plein : tous).sort(function (a, b) { return b.ok - a.ok || b.n - a.n; }).slice(0, 12).map(function (r) { return r.it; });
  }
  function extrait(it, s) {
    var x = it.x || ""; if (x.length <= 130) return x;
    var m = norm(s).split(" ").filter(function (w) { return VIDES.indexOf(w) < 0; })[0] || "", plat = x.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""), i = m ? plat.indexOf(racine(m)) : -1;
    var d = i > 80 ? x.lastIndexOf(" ", i - 40) + 1 : 0;
    return (d ? "… " : "") + x.slice(d, d + 130).replace(/\s\S*$/, "") + " …";
  }
  function dessine() {
    var s = q.value.trim();
    if (!s) {
      stat.textContent = "";
      res.innerHTML = '<p class="rech-t">Souvent recherché</p><div class="chips">' + IDEES.map(function (i) { return '<button type="button" class="chip">' + i + "</button>"; }).join("") + "</div>";
      return;
    }
    if (!idx) { res.innerHTML = "<p>Chargement…</p>"; return; }
    var l = cherche(s), n = norm(s), h = "";
    // Détresse : le 3114 d'abord, puis seulement des lignes d'écoute, jamais d'actualité sur l'aide à mourir
    var detresse = /me tuer|en finir|envie de mourir|(veux|voudrais) mourir|me suicider|idees suicidaires|envie de suicide/.test(n);
    if (detresse) l = idx.filter(function (it) { return /^(Malade \? Aidant|Avec nos proches|Petits Fr)/.test(it.t); });
    else if (/suicid/.test(n) && !/assist/.test(n)) l = l.filter(function (it) { return !/aide a mourir|assiste|euthanasi/.test(it.nt + it.nx); });
    if (detresse || /suicid/.test(n)) h += '<p class="rech-aide"><strong>Vous pensez au suicide, ou vous vous inquiétez pour quelqu\'un ?</strong><br>Appelez le <a href="tel:3114">3114</a> : gratuit, 24 h/24. Urgence vitale : <a href="tel:15">15</a> ou <a href="tel:112">112</a>.</p>';
    h += l.length ? "<ol>" + l.map(function (it) {
      var ext = /^https?:/.test(it.u);
      return '<li><a href="' + esc(it.u) + '"' + (ext ? ' target="_blank" rel="noopener"' : "") + '><span class="rech-ou">' + esc(it.r) + "</span><strong>" + esc(it.t) + "</strong><span>" + esc(extrait(it, s)) + "</span></a>" +
        (it.tel ? '<a class="rech-tel" href="tel:' + esc(it.tel[1]) + '">' + esc(it.tel[0]) + "</a>" : "") + "</li>";
    }).join("") + "</ol>" : "<p>Aucun résultat pour « " + esc(s) + " ». Essayez un mot plus simple, ou écrivez-nous à <a href=\"mailto:contact@telesme.fr\">contact@telesme.fr</a>.</p>";
    h += '<p class="rech-carte"><a href="structures.html?q=' + encodeURIComponent(s) + '">Chercher une structure près de « ' + esc(s) + " » sur la carte →</a></p>";
    if (!/^\d{5}$/.test(n) && l.length) h = h.replace(/<p class="rech-carte">.*$/, '<p class="rech-carte">Une équipe près de chez vous ? <a href="structures.html">Voir la carte →</a></p>');
    stat.textContent = l.length ? l.length + (l.length > 1 ? " résultats" : " résultat") : "Aucun résultat";
    res.innerHTML = h; res.scrollTop = 0;
  }
  function ouvre(s) {
    if (!charge) charge = fetch("recherche.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (a) {
      a.forEach(function (it) { it.nt = norm(it.t); it.nx = norm((it.x || "") + " " + it.r); }); idx = a; dessine();
    }).catch(function () { charge = null; res.innerHTML = "<p>La recherche n'a pas pu être chargée. Vérifiez votre connexion et réessayez.</p>"; });
    q.value = s || ""; dessine();
    if (!dlg.open) dlg.showModal();
    q.focus();
  }
  q.addEventListener("input", dessine);
  dlg.querySelector("form").addEventListener("submit", function (e) { e.preventDefault(); var a = res.querySelector("li a"); if (a) a.focus(); });
  dlg.addEventListener("click", function (e) {
    if (e.target === dlg || e.target.closest(".rech-x")) { dlg.close(); return; }
    var c = e.target.closest(".chip"); if (c) { q.value = c.textContent; dessine(); q.focus(); return; }
    var a = e.target.closest("a"); if (a && a.target !== "_blank") dlg.close();
  });
  document.querySelectorAll("[data-recherche]").forEach(function (b) { b.hidden = false; b.addEventListener("click", function () { ouvre(""); }); });
})();
