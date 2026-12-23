#!/usr/bin/env python3
"""
SEO de telesme.fr
-----------------
- ajoute dans chaque page l'adresse de référence (canonical), l'aperçu de partage
  (Open Graph / Twitter) et les données structurées (JSON-LD) ;
- écrit en dur dans les pages les actualités tirées de actualites.json
  (accueil : 3 dernières ; page Actualités : toutes), pour que Google les lise ;
- met à jour sitemap.xml (date de dernière modification).

À relancer après chaque modification d'une page ou de actualites.json :
    python3 outils/seo.py
Les blocs générés sont entre <!--seo--> … <!--/seo--> et <!--pre--> … <!--/pre-->.
"""
import html, json, re, subprocess
from datetime import date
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
            f'{e(n["theme"])}</span> {fdate(n["date"])}</div><h3>{e(n["titre"])}</h3><p>{e(n["texte"])}</p>'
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


def main():
    actus = sorted(json.loads((ROOT / "actualites.json").read_text("utf-8")), key=lambda n: n["date"], reverse=True)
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
        f.write_text(s, "utf-8")
        print("✓", page)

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
