"""Construit structures.json pour la carte telesme.fr.
Sources : DREES SAE 2025 (PALIA, HAD), FINESS géolocalisé (data.gouv), DAC (sante.fr)."""
import pandas as pd, json, re, sys, csv
from pyproj import Transformer

SAE, FINESS, DAC, OUT = sys.argv[1:5]
import os
CORR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corrections_structures.json"), encoding="utf-8"))
CORR = {k: v for k, v in CORR.items() if not k.startswith("_")}

TR = {c: Transformer.from_crs(f"EPSG:{c}", "EPSG:4326", always_xy=True) for c in ["2154","5490","2975","2972","4471"]}
VOIES = {"R":"rue","RTE":"route","AV":"avenue","BD":"boulevard","PL":"place","CHE":"chemin","ALL":"allée","IMP":"impasse",
 "QUA":"quartier","FG":"faubourg","CRS":"cours","RPT":"rond-point","TRA":"traverse","PTE":"porte","REM":"rempart","SQ":"square",
 "QU":"quai","LD":"lieu-dit","PRO":"promenade","ESP":"esplanade","CHS":"chaussée","SEN":"sentier","RES":"résidence","HAM":"hameau",
 "MTE":"montée","PARC":"parc","CAR":"carrefour","PAS":"passage","CITE":"cité","VOIE":"voie","ZA":"ZA","ZI":"ZI","ZAC":"ZAC","DOM":"domaine","CAMP":"campagne"}
PETITS = {"de","du","des","la","le","les","l","d","et","en","sur","sous","aux","au","à","a"}
SIGLES = {"CH","CHU","CHR","CHRU","CHI","CHIC","HAD","SSR","SMR","USP","EMSP","CLCC","APHM","APHP","AP-HP","HIA","GHU","GHT","EHPAD",
 "HCL","CHS","M2A","CPTS","PTA","DAC75","EPS","EPSM","MCO","GCS","CHPP","CHCB","GHRE","GHBS","CHIVA","HCO","ICG","HP","UGECAM","CMC","CRF","II","III","IV","SA","SAS","CMCO","DAC","ESPIC","IUCT","CMI","USLD"}

def titre(s, debut=True):
    if not s: return ""
    mots = re.split(r"(\s+|-|')", s.strip())
    out=[]; first=debut
    for m in mots:
        if not m or m.isspace() or m in "-'": out.append(m); continue
        if m.upper() in SIGLES: out.append(m.upper())
        elif m.lower() in PETITS and not first: out.append(m.lower())
        else: out.append(m[:1].upper()+m[1:].lower())
        first=False
    return re.sub(r"\s+"," ","".join(out)).replace("St ","Saint-" ).strip()

def tel(t):
    t=re.sub(r"\D","",t or "")
    return " ".join(t[i:i+2] for i in range(0,10,2)) if len(t)==10 else ""

def lit(enc, f): return pd.read_csv(f, sep=";", dtype=str, encoding=enc)
pal = lit("latin-1", f"{SAE}/PALIA_2025.csv").set_index("FI")
had = lit("latin-1", f"{SAE}/HAD_2025.csv").set_index("FI")
num = lambda v: int(float(v)) if isinstance(v,str) and re.match(r"^\d+(\.\d+)?$",v) else 0

info={}
for fi,r in pal.iterrows():
    d={}
    if r.PALIA_A6=="1": d["usp"]=num(r.PALIA_A8) or True
    if r.PALIA_A1=="1": d["lisp"]=num(r.PALIA_A2) or True
    if r.PALIA_A33=="1": d["emsp"]=True
    if r.PALIA_A44=="1": d["errspp"]=True
    if r.PALIA_A47=="1": d["hdj"]=num(r.PALIA_A48) or True
    if d: info[fi]=d
for fi in had.index: info.setdefault(fi,{})["had"]=True
for fi in CORR: info.setdefault(fi,{})

fin={}
with open(FINESS, encoding="utf-8") as f:
    for l in f:
        p=l.rstrip("\n").split(";")
        if p[0]=="structureet" and p[1] in info: fin.setdefault(p[1],{})["s"]=p
        elif p[0]=="geolocalisation" and p[1] in info: fin.setdefault(p[1],{})["g"]=p

out=[]; manque=[]
for fi,d in info.items():
    e=fin.get(fi,{})
    s,g=e.get("s"),e.get("g")
    if not s or not g: manque.append(fi); continue
    m=re.search(r"EPSG:(\d+)",g[4])
    if not m or m.group(1) not in TR: manque.append(fi); continue
    lon,lat=TR[m.group(1)].transform(float(g[2]),float(g[3]))
    voie=" ".join(x for x in [s[7], VOIES.get(s[8], s[8].lower()), titre(s[9], debut=False)] if x).strip()
    cpville=re.sub(r"\s+CEDEX.*$","",s[15]).strip()
    cp,_,ville=cpville.partition(" ")
    nom=titre(s[4] or s[3])
    rec={"id":fi,"n":nom,"a":voie,"cp":cp,"v":titre(ville),"d":s[14].title(),"t":tel(s[16]),
         "lat":round(lat,5),"lon":round(lon,5)}
    rec.update(d)
    for k,v in CORR.get(fi,{}).items():
        if k=="source": continue
        if v is False: rec.pop(k,None)
        else: rec[k]=v
    out.append(rec)

# DAC (sante.fr)
with open(DAC, encoding="utf-8-sig") as f:
    for r in csv.DictReader(f, delimiter=";"):
        if not r["lat"]: continue
        adr=r["adresse"]; mm=re.search(r"^(.*?),?\s*(\d{5})\s+(.*)$",adr)
        a,cp,v=(mm.group(1).strip(" ,"),mm.group(2),mm.group(3)) if mm else (adr,"","")
        nom=titre(r["nom"].strip())
        out.append({"id":"dac"+r["nid"],"n":nom,"a":a,"cp":cp,"v":v,"d":"","t":tel(r["telephone"]),
                    "lat":round(float(r["lat"]),5),"lon":round(float(r["lon"]),5),"dac":True,"u":r["url"]})

out.sort(key=lambda r:(r["cp"],r["n"]))
meta={"maj":"2026-12-21","sources":["DREES, SAE 2025 (base administrative, bordereaux PALIA et HAD)",
      "FINESS, extraction des établissements géolocalisés au 04/05/2026 (data.gouv.fr)",
      "Santé.fr (Service public d'information en santé), DAC, consulté le 21/12/2026"]}
json.dump({"meta":meta,"s":out}, open(OUT,"w",encoding="utf-8"), ensure_ascii=False, separators=(",",":"))
c=lambda k: sum(1 for r in out if r.get(k))
print("total",len(out),"usp",c("usp"),"lisp",c("lisp"),"emsp",c("emsp"),"errspp",c("errspp"),"hdj",c("hdj"),"had",c("had"),"dac",c("dac"),"manquants",manque)
