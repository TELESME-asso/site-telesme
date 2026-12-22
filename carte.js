/* Carte des structures de soins palliatifs – telesme.fr
   Données : data/structures-palliatives.json (voir outils/carte_structures.py) */
(function () {
  "use strict";

  // Ordre = priorité pour la couleur du point (la structure la plus spécialisée l'emporte)
  var TYPES = [
    { k: "usp",    court: "USP",    nom: "Unité de soins palliatifs", coul: "#D9480F",
      def: "Service hospitalier entièrement dédié aux soins palliatifs, pour les situations les plus complexes." },
    { k: "errspp", court: "ERRSPP", nom: "Équipe ressource régionale de soins palliatifs pédiatriques", coul: "#7B3FA0",
      def: "Équipe spécialisée dans l'accompagnement des enfants et adolescents gravement malades et de leurs familles." },
    { k: "emsp",   court: "EMSP",   nom: "Équipe mobile de soins palliatifs", coul: "#1F6FB2",
      def: "Équipe de conseil et de soutien qui se déplace auprès des soignants : services hospitaliers, EHPAD, parfois domicile." },
    { k: "hdj",    court: "HDJ",    nom: "Hôpital de jour de soins palliatifs", coul: "#0F8B8D",
      def: "Prise en charge à la journée, pour évaluer et soulager sans hospitalisation complète." },
    { k: "lisp",   court: "LISP",   nom: "Lits identifiés de soins palliatifs", coul: "#C98A0B",
      def: "Lits réservés aux soins palliatifs au sein de services hospitaliers (médecine, gériatrie, SMR…)." },
    { k: "had",    court: "HAD",    nom: "Hospitalisation à domicile", coul: "#3C8D3F",
      def: "Soins hospitaliers coordonnés au domicile, y compris en EHPAD, jusqu'à la fin de vie si la personne le souhaite." },
    { k: "dac",    court: "DAC",    nom: "Dispositif d'appui à la coordination", coul: "#6B7280",
      def: "Appui aux professionnels pour organiser les parcours complexes, dont les situations palliatives à domicile." }
  ];
  var actifs = {}; TYPES.forEach(function (t) { actifs[t.k] = true; });

  var $ = function (id) { return document.getElementById(id); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var norm = function (s) { return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); };
  var dep = function (cp) { return cp ? (cp.slice(0, 2) === "97" || cp.slice(0, 2) === "98" ? cp.slice(0, 3) : cp.slice(0, 2)) : ""; };

  var FRANCE = [[42.3, -4.8], [51.1, 8.2]];
  var carte = L.map("carte", { preferCanvas: true, zoomSnap: 0.25, zoomDelta: 0.5, scrollWheelZoom: false }).fitBounds(FRANCE);
  carte.on("focus click", function () { carte.scrollWheelZoom.enable(); });
  carte.on("blur", function () { carte.scrollWheelZoom.disable(); });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · Données DREES SAE 2025, FINESS, Santé.fr'
  }).addTo(carte);

  // Outre-mer : raccourcis
  var OM = [["Guadeloupe", 16.2, -61.55, 9], ["Martinique", 14.65, -61.02, 10], ["Guyane", 4.4, -53.1, 7],
            ["La Réunion", -21.13, 55.53, 10], ["Mayotte", -12.82, 45.15, 11]];
  var omCtl = L.control({ position: "bottomleft" });
  omCtl.onAdd = function () {
    var d = L.DomUtil.create("div", "carte-om");
    d.innerHTML = '<button type="button" data-z="fr">Hexagone</button>' + OM.map(function (o, i) {
      return '<button type="button" data-z="' + i + '">' + o[0] + "</button>"; }).join("");
    L.DomEvent.disableClickPropagation(d);
    d.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      if (b.dataset.z === "fr") carte.fitBounds(FRANCE); else { var o = OM[+b.dataset.z]; carte.setView([o[1], o[2]], o[3]); }
      centre = null;
    });
    return d;
  };
  omCtl.addTo(carte);

  var S = [], couche = L.layerGroup().addTo(carte), centre = null, marqueurCentre = null;

  function typesDe(s) { return TYPES.filter(function (t) { return s[t.k]; }); }
  function visible(s) { return TYPES.some(function (t) { return s[t.k] && actifs[t.k]; }); }
  function principal(s) { var l = TYPES.filter(function (t) { return s[t.k] && actifs[t.k]; }); return l[0] || typesDe(s)[0]; }

  function badge(t, s) {
    var v = s[t.k], extra = "";
    if (t.k === "usp" && typeof v === "number") extra = " · " + v + " lit" + (v > 1 ? "s" : "");
    if (t.k === "lisp" && typeof v === "number") extra = " · " + v + " lit" + (v > 1 ? "s" : "");
    if (t.k === "hdj" && typeof v === "number") extra = " · " + v + " place" + (v > 1 ? "s" : "");
    return '<span class="carte-badge" style="--c:' + t.coul + '" title="' + esc(t.nom) + '">' + t.court + extra + "</span>";
  }

  function fiche(s) {
    var adr = [s.a, [s.cp, s.v].filter(Boolean).join(" ")].filter(Boolean).join(", ");
    var dest = encodeURIComponent(s.lat + "," + s.lon);
    var h = '<div class="carte-fiche"><strong>' + esc(s.n) + "</strong>"
      + '<div class="carte-badges">' + typesDe(s).map(function (t) { return badge(t, s); }).join("") + "</div>"
      + (adr ? "<div>" + esc(adr) + "</div>" : "")
      + (s.t ? '<div><a href="tel:' + s.t.replace(/\s/g, "") + '">' + esc(s.t) + "</a> <span class=\"carte-mini\">(standard)</span></div>" : "")
      + '<div class="carte-liens"><a href="https://www.google.com/maps/dir/?api=1&destination=' + dest + '" target="_blank" rel="noopener">Itinéraire</a>'
      + (s.u ? ' · <a href="' + esc(s.u) + '" target="_blank" rel="noopener">Fiche Santé.fr</a>' : "")
      + "</div>"
      + '<div class="carte-maj-lien"><a href="' + mailMaj(s) + '">Mettre à jour cette fiche</a></div>'
      + "</div>";
    return h;
  }

  function mailMaj(s) {
    var sujet = "Carte des structures – mise à jour : " + s.n + " (" + s.id + ")";
    var corps = "Bonjour,\n\nJe souhaite mettre à jour la fiche suivante sur la carte de telesme.fr :\n"
      + s.n + " – " + [s.a, s.cp, s.v].filter(Boolean).join(" ") + " (réf. " + s.id + ")\n\n"
      + "Informations à corriger ou à ajouter (nom du service, adresse, téléphone direct, site internet, types de structures…) :\n\n\n"
      + "Mes coordonnées et ma fonction dans la structure :\n\n\nMerci.";
    return "mailto:contact@telesme.fr?subject=" + encodeURIComponent(sujet) + "&body=" + encodeURIComponent(corps);
  }

  function dessiner() {
    couche.clearLayers();
    S.forEach(function (s) {
      s._m = null;
      if (!visible(s)) return;
      var t = principal(s);
      var m = L.circleMarker([s.lat, s.lon], {
        radius: t.k === "usp" || t.k === "errspp" ? 7 : 5.5, color: "#fff", weight: 1.5,
        fillColor: t.coul, fillOpacity: 0.92
      }).bindPopup(function () { return fiche(s); }, { maxWidth: 300 });
      m.bindTooltip(esc(s.n), { direction: "top", offset: [0, -6] });
      m.addTo(couche); s._m = m;
    });
    lister();
  }

  function dist(a, b) {
    var R = 6371, r = Math.PI / 180, dLa = (b[0] - a[0]) * r, dLo = (b[1] - a[1]) * r;
    var x = Math.sin(dLa / 2) * Math.sin(dLa / 2) + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.sin(dLo / 2) * Math.sin(dLo / 2);
    return 2 * R * Math.asin(Math.sqrt(x));
  }

  var MAX = 60;
  function lister() {
    var b = carte.getBounds();
    var l = S.filter(function (s) { return s._m && b.contains([s.lat, s.lon]); });
    if (centre) {
      l.forEach(function (s) { s._d = dist(centre, [s.lat, s.lon]); });
      l.sort(function (x, y) { return x._d - y._d; });
    } else l.sort(function (x, y) { return (x.cp + x.n).localeCompare(y.cp + y.n, "fr"); });
    var tot = S.filter(function (s) { return s._m; }).length;
    $("carte-compte").textContent = l.length
      ? l.length + " structure" + (l.length > 1 ? "s" : "") + " dans cette zone" + (l.length > MAX ? " (les " + MAX + " " + (centre ? "plus proches" : "premières") + " ci-dessous ; zoomez pour affiner)" : "")
      : (tot ? "Aucune structure dans cette zone : dézoomez ou déplacez la carte." : "Aucun type de structure sélectionné.");
    $("carte-resultats").innerHTML = l.slice(0, MAX).map(function (s, i) {
      return '<li><button type="button" data-i="' + S.indexOf(s) + '"><span class="carte-nom">' + esc(s.n) + "</span>"
        + '<span class="carte-lieu">' + esc([s.cp, s.v].filter(Boolean).join(" ")) + (centre ? " · " + (s._d < 10 ? s._d.toFixed(1) : Math.round(s._d)) + " km" : "") + "</span>"
        + '<span class="carte-badges">' + typesDe(s).map(function (t) { return badge(t, s); }).join("") + "</span></button></li>";
    }).join("");
  }

  $("carte-resultats").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-i]"); if (!b) return;
    var s = S[+b.dataset.i];
    carte.setView([s.lat, s.lon], Math.max(carte.getZoom(), 13));
    if (s._m) s._m.openPopup();
    if (window.matchMedia("(max-width: 860px)").matches) $("carte").scrollIntoView({ behavior: "smooth", block: "center" });
  });

  carte.on("moveend", lister);

  // Filtres
  function filtres() {
    var f = $("carte-filtres");
    f.innerHTML = '<legend class="sr">Types de structures affichées</legend>' + TYPES.map(function (t) {
      var n = S.filter(function (s) { return s[t.k]; }).length;
      return '<label class="carte-chip" style="--c:' + t.coul + '" title="' + esc(t.nom) + '"><input type="checkbox" value="' + t.k + '"' + (actifs[t.k] ? " checked" : "")
        + '><span class="carte-pt"></span>' + t.court + ' <span class="carte-n">' + n + "</span></label>";
    }).join("") + '<button type="button" class="carte-tout" id="carte-tout">Tout afficher</button>';
    f.addEventListener("change", function (e) { if (e.target.value) { actifs[e.target.value] = e.target.checked; dessiner(); } });
    $("carte-tout").addEventListener("click", function () {
      TYPES.forEach(function (t) { actifs[t.k] = true; });
      f.querySelectorAll("input").forEach(function (i) { i.checked = true; });
      dessiner();
    });
    $("carte-legende").innerHTML = '<dl>' + TYPES.map(function (t) {
      var n = S.filter(function (s) { return s[t.k]; }).length;
      return '<dt><span class="carte-pt" style="--c:' + t.coul + '"></span>' + t.court + " – " + esc(t.nom) + ' <span class="carte-n">' + n + "</span></dt><dd>" + esc(t.def) + "</dd>";
    }).join("") + "</dl>";
  }

  // Recherche
  function poserCentre(ll, label, zoom) {
    centre = ll;
    if (marqueurCentre) carte.removeLayer(marqueurCentre);
    marqueurCentre = L.marker(ll, { title: label, keyboard: false }).addTo(carte).bindTooltip(esc(label));
    carte.setView(ll, zoom || 11);
  }

  function chercher(q) {
    var nq = norm(q); if (!nq) return;
    // 1. département (code ou nom)
    var deps = {}; S.forEach(function (s) { if (s.d) deps[norm(s.d)] = deps[norm(s.d)] || dep(s.cp); });
    var codeDep = /^(\d{2,3}|2a|2b)$/.test(nq) ? nq.toUpperCase() : deps[nq];
    if (codeDep) {
      var l = S.filter(function (s) { return s._m && dep(s.cp).toUpperCase() === codeDep; });
      if (l.length) {
        centre = null; if (marqueurCentre) { carte.removeLayer(marqueurCentre); marqueurCentre = null; }
        carte.fitBounds(L.latLngBounds(l.map(function (s) { return [s.lat, s.lon]; })).pad(0.1));
        return;
      }
    }
    // 2. commune présente dans la carte (évite les homonymes : Noyers 27, 45, 52, 89…)
    var parVille = S.filter(function (s) { return s._m && (norm(s.v) === nq || norm(s.cp + " " + s.v) === nq || norm(s.v + " " + s.cp) === nq || s.cp === nq); });
    if (parVille.length) {
      var c0 = parVille[0];
      poserCentre([c0.lat, c0.lon], [c0.cp, c0.v].join(" "), parVille.length > 1 ? 11 : 12);
      if (parVille.length === 1 && c0._m) c0._m.openPopup();
      return;
    }
    // 3. nom d'établissement
    var parNom = S.filter(function (s) { return s._m && norm(s.n + " " + s.v).indexOf(nq) > -1; });
    // 3. commune ou adresse (Base adresse nationale)
    fetch("https://api-adresse.data.gouv.fr/search/?limit=1&q=" + encodeURIComponent(q))
      .then(function (r) { return r.json(); })
      .then(function (j) {
        var f = j.features && j.features[0];
        var lieuFiable = f && f.properties.score > 0.55;
        if (lieuFiable && !(parNom.length && parNom.length < 15 && f.properties.score < 0.8)) {
          var c = f.geometry.coordinates;
          poserCentre([c[1], c[0]], f.properties.label, f.properties.type === "municipality" ? 11 : 13);
        } else if (parNom.length) montrer(parNom);
        else $("carte-compte").textContent = "Aucun résultat pour « " + q + " ». Essayez une ville ou un code postal.";
      })
      .catch(function () {
        if (parNom.length) montrer(parNom);
        else $("carte-compte").textContent = "Recherche de lieu indisponible pour le moment. Essayez le nom d'un établissement.";
      });
  }
  function montrer(l) {
    centre = null; if (marqueurCentre) { carte.removeLayer(marqueurCentre); marqueurCentre = null; }
    if (l.length === 1) { carte.setView([l[0].lat, l[0].lon], 14); l[0]._m.openPopup(); }
    else carte.fitBounds(L.latLngBounds(l.map(function (s) { return [s.lat, s.lon]; })).pad(0.15), { maxZoom: 13 });
  }

  $("carte-recherche").addEventListener("submit", function (e) { e.preventDefault(); chercher($("carte-q").value); });
  $("carte-moi").addEventListener("click", function () {
    if (!navigator.geolocation) { $("carte-compte").textContent = "La géolocalisation n'est pas disponible sur cet appareil."; return; }
    $("carte-compte").textContent = "Localisation en cours…";
    navigator.geolocation.getCurrentPosition(function (p) {
      poserCentre([p.coords.latitude, p.coords.longitude], "Votre position", 11);
    }, function () { $("carte-compte").textContent = "Position non disponible. Saisissez plutôt une ville ou un code postal."; },
    { timeout: 10000, maximumAge: 600000 });
  });

  fetch("data/structures-palliatives.json?v=20261222")
    .then(function (r) { return r.json(); })
    .then(function (j) {
      S = j.s;
      if (j.meta && j.meta.maj) {
        var d = new Date(j.meta.maj + "T12:00:00");
        $("carte-maj").textContent = d.toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
      }
      filtres(); dessiner();
      var P = new URLSearchParams(location.search), q = P.get("q"), id = P.get("id");
      var cible = id && S.filter(function (s) { return s.id === id; })[0];
      if (cible) {
        if (!cible._m) { TYPES.forEach(function (t) { actifs[t.k] = true; }); filtres(); dessiner(); }
        poserCentre([cible.lat, cible.lon], cible.n, 13);
        if (cible._m) cible._m.openPopup();
      } else if (q) { $("carte-q").value = q; chercher(q); }
    })
    .catch(function () { $("carte-compte").textContent = "Impossible de charger les structures. Rechargez la page."; });
})();
