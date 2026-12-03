from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).parent
OUT = HERE.parent / "frontend" / "public" / "social"
BG = Image.open(HERE / "fonts" / "bg.jpeg").convert("RGB")
LOGO = Image.open(HERE.parent / "frontend" / "public" / "icon-512.png").convert("RGB")
TAGLINE = "Servicios digitales con inteligencia artificial"
SITE = "onbuysolutions.com"

# nombre: (ancho, alto, x del texto como fracción, alto del título como fracción del alto, zona segura vertical)
BANNERS = {
    "facebook": (1640, 624, 0.12, 0.17, 1.0),
    "x": (1500, 500, 0.16, 0.19, 1.0),
    "linkedin": (1128, 191, 0.22, 0.30, 1.0),
    "youtube": (2560, 1440, 0.22, 0.26, 423 / 1440),
}


def font(size, weight):
    f = ImageFont.truetype(str(HERE / "fonts" / "Outfit.ttf"), size)
    f.set_variation_by_name(weight)
    return f


def banner(name, w, h, x_frac, title_frac, safe):
    img = ImageOps.fit(BG, (w, h), Image.LANCZOS, centering=(0.5, 0.55))
    d = ImageDraw.Draw(img)
    band = h * safe
    title = font(int(band * title_frac), "Black")
    sub = font(int(band * title_frac * 0.42), "Regular")
    site = font(int(band * title_frac * 0.36), "SemiBold")
    x = int(w * x_frac)
    gap = band * title_frac * 0.28
    total = title.size + gap + sub.size + gap + site.size
    y = (h - total) / 2
    d.text((x, y), "OnBuy", font=title, fill="#FFFFFF")
    d.text((x + d.textlength("OnBuy", font=title), y), "Solutions", font=title, fill="#38BDF8")
    y += title.size + gap
    d.text((x, y), TAGLINE, font=sub, fill="#CBD5E1")
    y += sub.size + gap
    d.text((x, y), SITE, font=site, fill="#38BDF8")
    img.save(OUT / f"banner-{name}.jpg", quality=92)


OUT.mkdir(parents=True, exist_ok=True)
LOGO.resize((1080, 1080), Image.LANCZOS).save(OUT / "perfil.jpg", quality=95)
for key, spec in BANNERS.items():
    banner(key, *spec)
