"""
Render the AgentShield logo to PNG / ICO assets with Pillow.

    python scripts/make_icons.py

Produces (in agentshield/ui/assets/):
  icon-192.png, icon-512.png, icon-maskable-512.png, apple-touch-icon.png,
  favicon.ico, agentshield.ico (Windows executable icon), social-preview.png
The drawing mirrors logo.svg (512-unit coordinate space).
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "agentshield" / "ui" / "assets"
SS = 4  # supersampling factor

CYAN, VIOLET, PINK = (77, 226, 255), (139, 123, 255), (255, 122, 217)
BG_A, BG_B = (18, 24, 51), (5, 6, 10)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def bezier(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        pts.append((mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
                    mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]))
    return pts


def shield_points(s):
    """Same path as logo.svg, scaled by s."""
    pts = []
    pts += bezier((256, 72), (300, 98), (352, 114), (404, 120))
    pts += [(404, 250)]
    pts += bezier((404, 250), (404, 350), (340, 412), (256, 448))
    pts += bezier((256, 448), (172, 412), (108, 350), (108, 250))
    pts += [(108, 120)]
    pts += bezier((108, 120), (160, 114), (212, 98), (256, 72))
    return [(x * s, y * s) for x, y in pts]


def linear_gradient(size, stops, diagonal=True):
    w, h = size
    grad = Image.new("RGB", (256, 1))
    for x in range(256):
        t = x / 255
        for i in range(len(stops) - 1):
            (t0, c0), (t1, c1) = stops[i], stops[i + 1]
            if t0 <= t <= t1:
                grad.putpixel((x, 0), lerp(c0, c1, (t - t0) / (t1 - t0 or 1)))
                break
    grad = grad.resize((max(w, h) * 2, max(w, h) * 2))
    if diagonal:
        grad = grad.rotate(-45, resample=Image.BICUBIC)
    left = (grad.width - w) // 2
    top = (grad.height - h) // 2
    return grad.crop((left, top, left + w, top + h))


def draw_logo(px, rounded=True, pad=0.0):
    """Return an RGBA logo of px*px. pad shrinks the artwork (for maskable icons)."""
    S = px * SS
    s = S / 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # Background tile
    bg = linear_gradient((S, S), [(0, BG_A), (1, BG_B)]).convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    if rounded:
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(112 * s), fill=255)
    else:
        mask.paste(255, (0, 0, S, S))
    img.paste(bg, (0, 0), mask)

    art = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # Halo
    halo = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((256 * s - 150 * s, 262 * s - 150 * s, 256 * s + 150 * s, 262 * s + 150 * s), fill=CYAN + (120,))
    halo = halo.filter(ImageFilter.GaussianBlur(70 * s))
    art = Image.alpha_composite(art, halo)

    pts = shield_points(s)
    # Shield fill
    smask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(smask).polygon(pts, fill=255)
    fill = linear_gradient((S, S), [(0, CYAN), (1, VIOLET)], diagonal=False).rotate(90).convert("RGBA")
    fill.putalpha(ImageChops.multiply(smask, Image.new("L", (S, S), 60)))
    art = Image.alpha_composite(art, fill)

    # Shield edge (gradient stroke) + glow
    emask = Image.new("L", (S, S), 0)
    ed = ImageDraw.Draw(emask)
    w = int(18 * s)
    ring_pts = pts + [pts[0]]
    ed.line(ring_pts, fill=255, width=w)
    for x, y in ring_pts:  # round every joint so corners and the apex stay smooth
        ed.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)
    edge = linear_gradient((S, S), [(0, CYAN), (0.6, VIOLET), (1, PINK)]).convert("RGBA")
    glow = edge.copy()
    glow.putalpha(emask.filter(ImageFilter.GaussianBlur(14 * s)))
    edge.putalpha(emask)
    art = Image.alpha_composite(art, glow)
    art = Image.alpha_composite(art, edge)

    # Orbit ring (rotated ellipse)
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((256 * s - 118 * s, 262 * s - 44 * s, 256 * s + 118 * s, 262 * s + 44 * s),
                                 outline=VIOLET + (220,), width=int(7 * s))
    ring = ring.rotate(24, center=(256 * s, 262 * s), resample=Image.BICUBIC)
    art = Image.alpha_composite(art, ring)

    # Core with glow
    core_glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(core_glow).ellipse((256 * s - 80 * s, 262 * s - 80 * s, 256 * s + 80 * s, 262 * s + 80 * s), fill=CYAN + (200,))
    art = Image.alpha_composite(art, core_glow.filter(ImageFilter.GaussianBlur(26 * s)))
    core = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core)
    for i in range(60, 0, -1):  # radial gradient: cyan edge -> white highlight
        t = i / 60
        r = 58 * s * t
        cx, cy = 256 * s - (1 - t) * 10 * s, 262 * s - (1 - t) * 12 * s
        cd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=lerp((255, 255, 255), CYAN, t ** 1.4) + (255,))
    art = Image.alpha_composite(art, core)
    ImageDraw.Draw(art).ellipse((358 * s - 10 * s, 214 * s - 10 * s, 358 * s + 10 * s, 214 * s + 10 * s), fill=(255, 255, 255, 255))

    if pad:
        inner = int(S * (1 - pad * 2))
        art = art.resize((inner, inner), Image.LANCZOS)
        canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        canvas.paste(art, ((S - inner) // 2, (S - inner) // 2), art)
        art = canvas

    # Clip artwork to the tile
    art_alpha = ImageChops.multiply(art.getchannel("A"), mask)
    art.putalpha(art_alpha)
    img = Image.alpha_composite(img, art)
    return img.resize((px, px), Image.LANCZOS)


def social_preview():
    W, H = 1280, 640
    img = linear_gradient((W, H), [(0, (12, 16, 34)), (1, BG_B)]).convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((840, 100, 1260, 520), fill=CYAN + (70,))
    ImageDraw.Draw(glow).ellipse((-200, 380, 400, 900), fill=VIOLET + (60,))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(120)))
    logo = draw_logo(320)
    img.alpha_composite(logo, (900, 160))

    def font(size, bold=True):
        for name in (["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    d = ImageDraw.Draw(img)
    d.text((90, 150), "AgentShield", font=font(96), fill=(238, 241, 248))
    d.text((94, 270), "The local-first gateway & firewall", font=font(40, False), fill=(195, 201, 216))
    d.text((94, 322), "for every AI agent", font=font(40, False), fill=(195, 201, 216))
    chips = ["Streaming", "15 providers", "49 integrations", "Loop breaker"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x = 94
    f = font(22)
    for c in chips:
        w = ld.textlength(c, font=f) + 32
        ld.rounded_rectangle((x, 420, x + w, 462), radius=21, outline=CYAN + (230,), width=2, fill=CYAN + (28,))
        ld.text((x + 16, 428), c, font=f, fill=CYAN + (255,))
        x += w + 10
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)
    d.text((94, 530), "v3.0  ·  github.com/argus1-core/Agentshield", font=font(24, False), fill=(138, 147, 168))
    return img.convert("RGB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    big = draw_logo(512)
    big.save(OUT / "icon-512.png")
    draw_logo(192).save(OUT / "icon-192.png")
    draw_logo(180, rounded=False).save(OUT / "apple-touch-icon.png")
    draw_logo(512, rounded=False, pad=0.1).save(OUT / "icon-maskable-512.png")
    draw_logo(256).save(OUT / "agentshield.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    draw_logo(64).save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    social_preview().save(OUT / "social-preview.png", optimize=True)
    for f in sorted(OUT.iterdir()):
        print(f"{f.name:28s} {f.stat().st_size:>8,d} bytes")


if __name__ == "__main__":
    main()
