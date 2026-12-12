"""Publish finished renders to the website.

    python publish.py quakes_3d [more names...] [--feature]
    python publish.py --cards       # rewrite every wallpaper's chapter-page pictures from its PNGs

For each name, copies out/<name>_{desktop,phone}.png to public/wallpapers/full/ and writes the
WebP previews the gallery shows (desktop 1920x1080, phone 516x1118) to public/wallpapers/preview/.
It also writes the pictures the chapter page shows to public/wallpapers/card/: the desktop render at
1920, 960 and 640 wide (<name>_d1920.webp ...), the phone at 516 and 258 (<name>_p516.webp ...) and the
tabs' thumbnail (<name>_thumb.webp, 480x270). These keep the thin lines bright (see shrink()); the
previews stay plain, since the fullscreen viewer shows them first and then the PNG itself.
--feature also writes the front page's large stills (no-WebGL fallback) to public/wallpapers/feature/
as <name>_d.webp (2560x1440) and <name>_p.webp (860x1864).
Then run `npm run sizes` so the download buttons show the new file sizes.
"""
import os, shutil, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "..", "public", "wallpapers")
PREVIEW = {"desktop": (1920, 1080), "phone": (516, 1118)}
CARD = {"desktop": [("d1920", 1920), ("d960", 960), ("d640", 640), ("thumb", 480)], "phone": [("p516", 516), ("p258", 258)]}
FEATURE = {"desktop": ("d", (2560, 1440)), "phone": ("p", (860, 1864))}

feature = "--feature" in sys.argv


def shrink(a, W):
    """Shrink a render to W wide without losing its lines. A plain resize averages a 1 px line with
    the black around it, so at a quarter of the size it shows at a quarter of its light and the picture
    goes dark. Here each block of k x k pixels gives mostly its brightest pixel (a line keeps its light,
    as if drawn at this size) and a little of its mean (glows stay soft); then a plain resize finishes."""
    H0, W0, _ = a.shape
    k = int(W0 // W)
    if k > 1:
        h, w = H0 // k * k, W0 // k * k
        b = a[:h, :w].reshape(h // k, k, w // k, k, 3)
        a = 0.7 * b.max((1, 3)) + 0.3 * b.mean((1, 3))
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    return im.resize((W, round(H0 * W / W0)), Image.LANCZOS)


def cards(name):
    total = 0
    os.makedirs(os.path.join(PUBLIC, "card"), exist_ok=True)
    for kind, outs in CARD.items():
        a = np.asarray(Image.open(os.path.join(PUBLIC, "full", f"{name}_{kind}.png")).convert("RGB"), np.float32) / 255
        for tag, W in outs:
            dst = os.path.join(PUBLIC, "card", f"{name}_{tag}.webp")
            shrink(a, W).save(dst, "WEBP", quality=84, method=6)
            total += os.path.getsize(dst)
    return total


if "--cards" in sys.argv:
    names = sorted(f[: -len("_desktop.png")] for f in os.listdir(os.path.join(PUBLIC, "full")) if f.endswith("_desktop.png"))
    print(len(names), "wallpapers,", sum(cards(n) for n in names) // 1024, "KB of pictures")
for name in [a for a in sys.argv[1:] if not a.startswith("--")]:
    for kind, size in PREVIEW.items():
        src = os.path.join(HERE, "out", f"{name}_{kind}.png")
        shutil.copyfile(src, os.path.join(PUBLIC, "full", f"{name}_{kind}.png"))
        im = Image.open(src).convert("RGB").resize(size, Image.LANCZOS)
        dst = os.path.join(PUBLIC, "preview", f"{name}_{kind}.webp")
        im.save(dst, "WEBP", quality=85, method=6)
        print(f"{name}_{kind}: png {os.path.getsize(src) / 1e6:.1f} MB, preview {os.path.getsize(dst) / 1e3:.0f} KB")
        if feature:
            tag, fsize = FEATURE[kind]
            fdst = os.path.join(PUBLIC, "feature", f"{name}_{tag}.webp")
            Image.open(src).convert("RGB").resize(fsize, Image.LANCZOS).save(fdst, "WEBP", quality=85, method=6)
            print(f"  feature {os.path.basename(fdst)}: {os.path.getsize(fdst) / 1e3:.0f} KB")
    cards(name)
