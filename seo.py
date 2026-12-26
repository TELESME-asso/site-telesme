#!/usr/bin/env python3
"""
SEO de telesme.fr
-----------------
- ajoute dans chaque page l'adresse de référence (canonical), l'aperçu de partage
  (Open Graph / Twitter) et les données structurées (JSON-LD) ;
- écrit en dur dans les pages les actualités tirées de actualites.json
  (accueil : 3 dernières ; page Actualités : toutes), pour que Google les lise ;
- met à jour sitemap.xml (date de dernière modification) ;
- écrit dans formation.html les diplômes tirés de formations.json ;
- écrit recherche.json, l'index de la recherche du site (lu par site.js).

À relancer après chaque modification d'une page ou de actualites.json :
    python3 outils/seo.py
Les blocs générés sont entre <!--seo--> … <!--/seo--> et <!--pre--> … <!--/pre-->.
"""
import html, json, re, subprocess, unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.telesme.fr"
IMG = SITE + "/images/og-telesme.jpg"
IMG_WEBINAIRE = SITE + "/images/og-webinaire-22-janvier-2027.jpg"
INSCRIPTION = "https://zoom.us/meeting/register/wS8vkWDdQEW8h6d-DPtrFA"

ORGA = {
    "@type": "NGO",
    "@id": SITE + "/#association",
    "name": "TELESME",
    "alternateName": "Association TELESME",
    "description": "Association de promotion et de développement des soins palliatifs. Ressources pour toute la France, actions de terrain en Moselle.",
    "url": SITE + "/",
    "logo": SITE + "/images/logo.png",
    "email": "contact@telesme.fr",
    "address": {"@type": "PostalAddress", "streetAddress": "Hôpital de Freyming-Merlebach, 2 rue de France",
                "postalCode": "57800", "addressLocality": "Freyming-Merlebach", "addressRegion": "Grand Est", "addressCountry": "FR"},
    "areaServed": "France",
    "sameAs": ["https://www.youtube.com/channel/UCmNjUZ9MDdOqMtSrIS0aoPw", "https://www.facebook.com/association.telesme",
               "https://www.linkedin.com/company/association-telesme/"],
}

WEBINAIRE = {
    "@type": "EducationEvent",
    "name": "« Et maintenant, que vais-je faire ? » Réflexions sur la demande de mort à l'heure de la nouvelle loi",
    "description": "Webinaire n° 2 du cycle « Prendre soin » de TELESME, avec le Pr Éric Fiat, philosophe. Gratuit, ouvert à tous, sur inscription.",
    "startDate": "2027-01-22T12:30:00+01:00",
    "endDate": "2027-01-22T13:45:00+01:00",
    "eventStatus": "https://schema.org/EventScheduled",
    "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
    "location": {"@type": "VirtualLocation", "url": INSCRIPTION},
    "image": [IMG_WEBINAIRE, SITE + "/images/affiche-22-janvier-2027.jpg"],
    "organizer": {"@id": SITE + "/#association"},
    "performer": {"@type": "Person", "name": "Éric Fiat", "jobTitle": "Philosophe"},
    "isAccessibleForFree": True,
    "inLanguage": "fr",
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
               "url": INSCRIPTION, "validFrom": "2026-12-01T00:00:00+01:00"},
}

# Titres retravaillés (mots que les gens cherchent : soins palliatifs, Moselle, webinaire…)
TITRES = {
    "index.html": "TELESME – Soins palliatifs : s'informer partout en France, agir en Moselle",
    "prendre-soin.html": "Webinaires « Prendre soin » sur les soins palliatifs – TELESME",
    "contact.html": "Contact – TELESME, association de soins palliatifs (Moselle)",
    "ressources.html": "Ressources sur les soins palliatifs et la fin de vie – TELESME",
}
DESCRIPTIONS = {
    "contact.html": "Contacter l'association TELESME (soins palliatifs) : hôpital de Freyming-Merlebach, 2 rue de France, 57800 Freyming-Merlebach, contact@telesme.fr.",
}

T_COUL = {"Lois et décrets": "#9A4410", "Recommandations": "#0b5d63", "Études et pratiques": "#16213D", "Actualité régionale": "#C2560F"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
e = lambda s: html.escape(str(s), quote=True)


def fdate(d):
    y, m, j = map(int, d.split("-"))
    return f"{j} {MOIS[m - 1]} {y}"


def carte(n):  # même rendu que actus.js
    return (f'<article class="card actu"><div class="when"><span class="tag" style="background:{T_COUL.get(n["theme"], "#16213D")}">'
            f'{e(n["theme"])}</span> {fdate(n["date"])}</div><h3 id="{n["ancre"]}">{e(n["titre"])}</h3><p>{e(n["texte"])}</p>'
            f'<a href="{e(n["url"])}" rel="noopener">Source : {e(n["source"])} →</a></article>')


def jsonld(page, url, titre, desc, actus):
    g = [dict(ORGA), {"@type": "WebPage", "@id": url, "url": url, "name": titre, "description": desc,
                      "inLanguage": "fr", "isPartOf": {"@id": SITE + "/#site"}}]
    if True:  # le site, référencé par chaque page
        g.append({"@type": "WebSite", "@id": SITE + "/#site", "url": SITE + "/", "name": "TELESME",
                  "publisher": {"@id": SITE + "/#association"}, "inLanguage": "fr"})
    if page in ("index.html", "prendre-soin.html"):
        g.append(WEBINAIRE)
    if page == "actualites.html":
        g.append({"@type": "ItemList", "name": "Actualités des soins palliatifs", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": n["url"], "name": n["titre"]} for i, n in enumerate(actus)]})
    for x in g:
        x.setdefault("@context", "https://schema.org")
    return {"@context": "https://schema.org", "@graph": [{k: v for k, v in x.items() if k != "@context"} for x in g]}


def bloc(page, url, titre, desc, actus):
    img = IMG_WEBINAIRE if page == "prendre-soin.html" else IMG
    ld = json.dumps(jsonld(page, url, titre, desc, actus), ensure_ascii=False).replace("</", "<\\/")
    m = [f'<link rel="canonical" href="{url}">',
         '<meta property="og:type" content="website">',
         '<meta property="og:site_name" content="TELESME">',
         '<meta property="og:locale" content="fr_FR">',
         f'<meta property="og:url" content="{url}">',
         f'<meta property="og:title" content="{e(titre)}">',
         f'<meta property="og:description" content="{e(desc)}">',
         f'<meta property="og:image" content="{img}">',
         '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
         '<meta name="twitter:card" content="summary_large_image">',
         f'<script type="application/ld+json">{ld}</script>']
    return "<!--seo-->\n" + "\n".join(m) + "\n<!--/seo-->"


def slug(t):
    t = unicodedata.normalize("NFD", html.unescape(t).lower().replace("œ", "oe")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:48]


def ancres(s):
    """Donne une adresse (id) aux fiches des annuaires, pour que la recherche y mène directement."""
    pris = set(re.findall(r'\bid="([^"]+)"', s))

    def f(m):
        i = "f-" + slug(m.group(2))
        if i in pris:
            return m.group(0)
        pris.add(i)
        return f'<div class="card" id="{i}">{m.group(1)}'
    s = re.sub(r'<div class="card">(<h[34][^>]*>(.*?)</h[34]>)', f, s)

    def g(m):  # titres et questions sans adresse
        i = "t-" + slug(re.sub(r"<b>\d+</b>|<[^>]+>", " ", m.group(4)))
        if i in pris or i == "t-":
            return m.group(0)
        pris.add(i)
        return f'<{m.group(1)} id="{i}"{m.group(2)}>{m.group(3)}{m.group(4)}'
    s = re.sub(r'(?<!<summary><div>)<(h[23])((?: style="[^"]*")?)>()([^\n]*?</h[23]>)', g, s)
    s = re.sub(r'<(details)()>(\s*<summary>)([^\n]*?</summary>)', g, s)
    # une fiche a déjà son adresse : pas de seconde sur son titre
    return re.sub(r'(<div class="card" id="f-[^"]+"><h[34]) id="t-[^"]+"', r"\1", s)


RUBRIQUES = {"index.html": "Accueil", "soins-palliatifs.html": "Les soins palliatifs", "professionnels.html": "Professionnels", "formation.html": "Se former",
             "structures.html": "Trouver une structure", "prendre-soin.html": "Prendre soin", "actualites.html": "Actualités",
             "ressources.html": "Ressources", "association.html": "L'association", "presse-souvenirs.html": "Presse et souvenirs", "contact.html": "Contact",
             "aidants.html": "Aidants et deuil", "aides.html": "Aides", "referencer-association.html": "Associations", "soutenez-nous.html": "Nous soutenir", "mentions-legales.html": "Mentions légales"}


class Index(HTMLParser):
    """Découpe une page en entrées : une par titre, une par document à télécharger."""
    VIDES = {"img", "br", "input", "link", "meta", "hr", "source", "path", "circle"}

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.page, self.pile, self.out, self.cur, self.doc, self.titre = page, [], [], None, None, None
        self.dans = False

    def handle_starttag(self, t, a):
        a = dict(a)
        c = (a.get("class") or "").split()
        if t in self.VIDES:
            self.handle_data(" ")
            return
        muet = t in ("script", "style", "button", "form", "svg") or "conte-texte" in c or a.get("id") == "actus" or "une" in c or "portes" in c or "dipl" in c
        self.pile.append((t, a.get("id"), muet, "docs" in c))
        if t == "main":
            self.dans = True
        if not self.dans or any(x[2] for x in self.pile):
            return
        volet = any(x[0] == "summary" for x in self.pile[:-1])
        if t in ("h1", "h2", "h3", "h4", "summary"):
            anc = next((x[1] for x in reversed(self.pile) if x[1]), None)
            if volet and self.cur and not self.cur["t"].strip():
                self.cur["h"] = t  # titre d'un volet : l'entrée est déjà ouverte par <summary>
            else:
                self.cur = {"t": "", "x": "", "u": self.page + ("#" + anc if anc and t != "h1" else ""), "h": t}
                self.out.append(self.cur)
            self.titre = t
        elif t == "small" and volet:
            self.titre = None
        elif t == "a":
            if any(x[3] for x in self.pile):
                self.doc = {"t": "", "x": "Document" if a["href"].lower().endswith(".pdf") else "Site", "u": a["href"], "h": "doc"}
                self.out.append(self.doc)
            elif self.cur and a.get("href", "").startswith("tel:+") and "tel" not in self.cur and self.cur["h"] in ("h3", "h4"):
                self.cur["tel"] = ["", a["href"][4:]]
        self.handle_data(" ")

    def handle_endtag(self, t):
        if not any(x[0] == t for x in self.pile):
            return
        while self.pile and self.pile.pop()[0] != t:
            pass
        if t == self.titre:
            self.titre = None
        if t == "a":
            self.doc = None
        if t == "main":
            self.dans = False

    def handle_data(self, d):
        if not self.dans or any(x[2] for x in self.pile):
            return
        if self.doc is not None:
            self.doc["t"] += d
        elif self.titre and self.cur:
            self.cur["t"] += d
        elif self.cur:
            self.cur["x"] += d
            if self.pile and self.pile[-1][0] == "a" and self.cur.get("tel") and not self.cur["tel"][0]:
                self.cur["tel"][0] = d.strip()


THEMES = [("palliatif", "Soins palliatifs", "DU et DIU, dans toutes les régions"),
          ("douleur", "Douleur", "Capacités pour les médecins, DU et DIU pour tous les soignants"),
          ("enfant", "Enfant", "Douleur et soins palliatifs pédiatriques"),
          ("deuil", "Deuil, aidants et soins de support", "Accompagner les endeuillés et les proches"),
          ("ethique", "Éthique et fin de vie", "Réfléchir et décider en équipe"),
          ("master", "Masters et internat", "Recherche, encadrement, formation des internes")]


def formations():
    """Lit formations.json, donne une adresse à chaque diplôme et l'écrit dans formation.html."""
    f = ROOT / "formation.html"
    lst = json.loads((ROOT / "formations.json").read_text("utf-8"))
    vus = {}
    out = []
    for cle, titre, sous in THEMES:
        l = [x for x in lst if x["theme"] == cle]
        o = []
        for x in l:
            i = "d-" + slug(x["type"] + " " + x["titre"] + " " + x["liens"][0]["lieu"])[:60]
            vus[i] = vus.get(i, 0) + 1
            x["id"] = i + (f"-{vus[i]}" if vus[i] > 1 else "")
            o.append(f'<li id="{x["id"]}" data-r="{e("|".join(x["regions"]))}"><span class="typ">{e(x["type"])}</span><strong>{e(x["titre"])}</strong>'
                     + (f'<p>{e(x["note"])}</p>' if x["note"] else "") + (f'<p class="etat">{e(x["etat"])}</p>' if x["etat"] else "")
                     + '<div class="lieux">' + "".join(f'<a href="{e(y["url"])}" target="_blank" rel="noopener">{e(y["lieu"])}</a>' for y in x["liens"]) + "</div></li>")
        out.append(f'<details class="pli" id="{cle}"><summary><div><h2>{e(titre)}</h2><small>{e(sous)} · {len(l)} formations</small></div></summary><div>\n<ul class="dipl">\n' + "\n".join(o) + "\n</ul>\n</div></details>")
    s = f.read_text("utf-8")
    s = re.sub(r"<!--formations-->.*?<!--/formations-->", lambda m: "<!--formations-->\n" + "\n".join(out) + "\n<!--/formations-->", s, flags=re.S)
    f.write_text(s, "utf-8")
    return lst


def recherche(pages, actus, diplomes):
    net = lambda s: re.sub(r"\s+", " ", s).replace(" ,", ",").replace(" .", ".").strip()
    idx = []
    for page in pages:
        p = Index(page)
        p.feed((ROOT / page).read_text("utf-8"))
        for x in p.out:
            t = re.sub(r"^\d+\s*(?=\D)", "", net(x["t"])) if x["h"] == "summary" else net(x["t"])
            if not t or page == "404.html" or t.startswith("Lire la suite"):
                continue
            u = x["u"].replace("index.html", "./", 1) if page == "index.html" else x["u"]
            txt = re.sub(r"(Voir|Lire|Ouvrir|Télécharger)[^.→]{0,45}→", "", x["x"])
            if x.get("tel"):
                txt = txt.replace(x["tel"][0], "", 1)
            o = {"t": t, "x": net(txt)[:700], "u": u, "r": RUBRIQUES.get(page, "")}
            if x["h"] == "h1" and page != "index.html":
                o["p"] = 4
            elif x["h"] == "h2":
                o["p"] = 2
            elif page in ("index.html", "mentions-legales.html"):
                o["p"] = -2
            if x.get("tel") and x["tel"][0]:
                o["tel"] = x["tel"]
            idx.append(o)
    for x in diplomes:
        lieux = ", ".join(y["lieu"] for y in x["liens"])
        idx.append({"t": f'{x["type"]} {x["titre"]}', "x": lieux + ". " + " ".join(filter(None, [x["note"], x["etat"], ", ".join(x["regions"])])), "u": "formation.html#" + x["id"], "r": "Se former · " + lieux, "p": -1})
    for n in actus:
        idx.append({"t": n["titre"], "x": n["texte"][:700], "u": "actualites.html#" + n["ancre"], "r": "Actualité · " + fdate(n["date"])})
    (ROOT / "recherche.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
    print("✓ recherche.json :", len(idx), "entrées")


def main():
    actus = sorted(json.loads((ROOT / "actualites.json").read_text("utf-8")), key=lambda n: n["date"], reverse=True)
    vues = {}
    for n in actus:  # même adresse que dans actus.js : a-date, puis a-date-2 le même jour
        k = vues[n["date"]] = vues.get(n["date"], 0) + 1
        n["ancre"] = "a-" + n["date"] + (f"-{k}" if k > 1 else "")
    diplomes = formations()
    pages = sorted(p.name for p in ROOT.glob("*.html"))
    for page in pages:
        f = ROOT / page
        s = f.read_text("utf-8")
        if page in TITRES:
            s = re.sub(r"<title>[^<]*</title>", f"<title>{e(TITRES[page])}</title>", s, count=1)
        if page in DESCRIPTIONS:
            s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + e(DESCRIPTIONS[page]), s, count=1)
        titre = html.unescape(re.search(r"<title>([^<]*)</title>", s).group(1))
        desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', s).group(1))
        url = SITE + "/" + ("" if page == "index.html" else page)
        s = re.sub(r"\n?<!--seo-->.*?<!--/seo-->", "", s, flags=re.S)
        s = s.replace("</head>", bloc(page, url, titre, desc, actus) + "\n</head>", 1)
        # actualités écrites en dur (le script actus.js les remplace ensuite à l'identique)
        box = re.search(r'(<div[^>]*\bid="actus"[^>]*>)(?:<!--pre-->.*?<!--/pre-->)?</div>', s, flags=re.S)
        if box:
            lim = re.search(r'data-limit="(\d+)"', box.group(1))
            lst = actus[: int(lim.group(1))] if lim else actus
            s = s[: box.start()] + box.group(1) + "<!--pre-->" + "".join(map(carte, lst)) + "<!--/pre--></div>" + s[box.end():]
        s = ancres(s)
        f.write_text(s, "utf-8")
        print("✓", page)
    recherche(pages, actus, diplomes)

    # sitemap : date de dernière modification de chaque page (git), sinon aujourd'hui
    def lastmod(p):
        try:
            out = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cs", "--", p], capture_output=True, text=True).stdout.strip()
        except Exception:
            out = ""
        st = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", p], capture_output=True, text=True).stdout.strip()
        return date.today().isoformat() if st or not out else out
    urls = [p for p in pages if p != "404.html"]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in urls:
        loc = SITE + "/" + ("" if p == "index.html" else p)
        xml.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod(p)}</lastmod></url>")
    xml.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n", "utf-8")
    print("✓ sitemap.xml")


if __name__ == "__main__":
    main()
