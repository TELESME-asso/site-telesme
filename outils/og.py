"""Régénère l'image d'aperçu générale (Open Graph, 1200 x 630) de telesme.fr : images/og-telesme.jpg.

Usage : python3 outils/og.py   (depuis la racine du dépôt)
Polices : Crimson Text (titre) et Inter (texte), installées sur le système.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images"
W, H = 1200, 630
CREME = (250, 243, 233)
ENCRE = (22, 33, 61)
DOUX = (74, 84, 112)
ORANGE = (239, 122, 40)
BRUN = (154, 68, 16)

TITRE = "/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-SemiBold.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"


def generer():
    im = Image.new("RGB", (W, H), CREME)
    # Photo à gauche (520 px), recadrée sur les trois personnes
    photo = Image.open(IMG / "accueil-rires-partages.webp").convert("RGB").resize((H, H), Image.LANCZOS)
    gauche = int(H * 0.52 - 260)
    im.paste(photo.crop((gauche, 0, gauche + 520, H)), (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((520, 0, 527, H), fill=ORANGE)
    # Logo
    logo = Image.open(IMG / "logo.png").convert("RGBA").resize((132, 132), Image.LANCZOS)
    x = 594
    im.paste(logo, (x, 52), logo)
    # Textes
    d.multiline_text((x, 205), "Les soins palliatifs\nau cœur de la vie.", font=ImageFont.truetype(TITRE, 62),
                     fill=ENCRE, spacing=2)
    d.text((x, 365), "INFORMER  •  SENSIBILISER  •  ACCOMPAGNER", font=ImageFont.truetype(INTER.format("SemiBold"), 17),
           fill=BRUN)
    d.multiline_text((x, 410), "Association de promotion des soins palliatifs\nen Moselle-Est : webinaires, soirées médicales,\nressources.",
                     font=ImageFont.truetype(INTER.format("Regular"), 24), fill=DOUX, spacing=8)
    d.text((x, 538), "telesme.fr", font=ImageFont.truetype(INTER.format("Bold"), 26), fill=BRUN)
    im.save(IMG / "og-telesme.jpg", "JPEG", quality=86, optimize=True, progressive=True)
    print("✓ og-telesme.jpg", (IMG / "og-telesme.jpg").stat().st_size // 1024, "Ko")


if __name__ == "__main__":
    generer()
