"""Generate Babarify Media Player's logo and app icons from the source artwork (0.12 branding).

Source: branding/source/Gold Coin Icon.jpg, 2000 x 2000: a gold play button on a green coin with gold rings,
on a white page with a soft shadow under it. The coin is an exact circle (centre 1000, 999; radius 890,
measured), so it is cut out with a smooth circular edge: the white page and the shadow go.

It writes, into branding/icon/ and the Windows app's resources:

- babarify-logo.png: the coin, for the side bar and Home's banner, on any theme;
- PNG sizes and a multi-size Windows .ico of the coin, in every size Windows asks for at 100-250 % scaling;

and, for the Android app (android/player):

- the launcher icon: an adaptive icon (the coin on its own deep green) and a plain round one;
- brand_icon.png and brand_logo.png: the coin, for the intro, the home-screen widget and the top of Home.

Usage:  python branding/generate_icon.py   (requires Pillow and numpy)
"""

import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).parent
MARK = ROOT / "source" / "Gold Coin Icon.jpg"
CENTRE, RADIUS = (1000.0, 999.0), 890.0  # the coin's circle in the source, in pixels
EDGE = 2.5  # the cut is this many pixels inside the coin's edge, so no white from the page shows
OUT = ROOT / "icon"
APP_RESOURCES = ROOT.parent / "src" / "babarify_frame" / "resources" / "icons"
APP_PNG_SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]  # every size a scaled taskbar asks for
PNG_SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256, 512, 1024]
ICO_SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
LOGO_WIDTH = 1024
ANDROID_RES = ROOT.parent / "android" / "player" / "app" / "src" / "main" / "res"
# Android densities: launcher icon size (48 dp) and adaptive layer size (108 dp) in pixels.
DENSITIES = {"mdpi": 1.0, "hdpi": 1.5, "xhdpi": 2.0, "xxhdpi": 3.0, "xxxhdpi": 4.0}
# The launcher shows about the middle 72 dp of the 108 dp layer through its own shape: the coin fills it.
FOREGROUND_DP = 72
LAUNCHER_GREEN = (10, 61, 42)  # the coin's deep green, behind it where a launcher's shape is wider


def coin() -> Image.Image:
    """The coin alone, on transparency, cropped to its circle."""
    image = Image.open(MARK).convert("RGB")
    height, width = image.height, image.width
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    distance = np.hypot(xs - CENTRE[0], ys - CENTRE[1])
    alpha = np.clip(RADIUS - EDGE - distance + 0.5, 0, 1)  # a one-pixel smooth edge
    rgba = np.dstack([np.asarray(image), (alpha * 255).astype(np.uint8)])
    cut = Image.fromarray(rgba, "RGBA")
    box = cut.getchannel("A").getbbox()
    return cut.crop(box) if box else cut


def resized(image: Image.Image, size: int) -> Image.Image:
    small = image.resize((size, size), Image.Resampling.LANCZOS)
    if size <= 48:
        small = small.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=1))
    return small


def android(mark: Image.Image) -> None:
    for name, scale in DENSITIES.items():
        folder = ANDROID_RES / f"mipmap-{name}"
        folder.mkdir(parents=True, exist_ok=True)
        resized(mark, round(48 * scale)).save(folder / "ic_launcher.png")
        layer = round(108 * scale)
        foreground = Image.new("RGBA", (layer, layer), (0, 0, 0, 0))
        art = resized(mark, round(FOREGROUND_DP * scale))
        foreground.alpha_composite(art, ((layer - art.width) // 2, (layer - art.height) // 2))
        foreground.save(folder / "ic_launcher_foreground.png")
    nodpi = ANDROID_RES / "drawable-nodpi"
    nodpi.mkdir(parents=True, exist_ok=True)
    resized(mark, 384).save(nodpi / "brand_icon.png")
    resized(mark, 384).save(nodpi / "brand_logo.png")
    (nodpi / "brand_logo_light.png").unlink(missing_ok=True)  # the coin suits light pages as it is
    r, g, b = LAUNCHER_GREEN
    (ANDROID_RES / "values" / "ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        f'    <color name="ic_launcher_background">#{r:02X}{g:02X}{b:02X}</color>\n</resources>\n',
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "png").mkdir(exist_ok=True)
    mark = coin()
    resized(mark, LOGO_WIDTH).save(OUT / "babarify-logo.png")
    icons = {size: resized(mark, size) for size in PNG_SIZES}
    for size, image in icons.items():
        image.save(OUT / "png" / f"babarify-frame-{size}.png")
    largest = icons[max(ICO_SIZES)]
    largest.save(OUT / "babarify-frame.ico", sizes=[(s, s) for s in ICO_SIZES],
                 append_images=[icons[s] for s in ICO_SIZES if s != max(ICO_SIZES)])  # fmt: skip
    APP_RESOURCES.mkdir(parents=True, exist_ok=True)
    for size in APP_PNG_SIZES:
        shutil.copy2(OUT / "png" / f"babarify-frame-{size}.png", APP_RESOURCES / f"babarify-frame-{size}.png")
    for name in ("babarify-frame.ico", "babarify-logo.png"):
        shutil.copy2(OUT / name, APP_RESOURCES / name)
    # The neon branding's extra pictures are no longer used: its light versions and the name picture.
    for folder in (OUT, APP_RESOURCES):
        for old in ("babarify-logo-light.png", "babarify-wordmark.png", "babarify-wordmark-light.png"):
            (folder / old).unlink(missing_ok=True)
    android(mark)
    print(f"Logo, {len(PNG_SIZES)} PNG sizes and the .ico written to {OUT}, {APP_RESOURCES}, {ANDROID_RES}")


if __name__ == "__main__":
    main()
