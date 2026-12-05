from pathlib import Path
from PIL import Image, ImageDraw

assets = Path(__file__).resolve().parent.parent / "assets"
assets.mkdir(exist_ok=True)
image = Image.new("RGBA", (512, 512))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((0, 0, 511, 511), radius=120, fill="#2563eb")
for center in [(192, 192), (320, 320)]:
    layer = Image.new("RGBA", (512, 512))
    pen = ImageDraw.Draw(layer)
    pen.rounded_rectangle((center[0]-112, center[1]-58, center[0]+112, center[1]+58), radius=58, outline="white", width=32)
    layer = layer.rotate(-45, center=center, resample=Image.Resampling.BICUBIC)
    image.alpha_composite(layer)
if not (assets / "omnilnk.png").exists():
    image.save(assets / "omnilnk.png")
if not (assets / "omnilnk.ico").exists():
    with Image.open(assets / "omnilnk.png") as logo:
        logo.save(assets / "omnilnk.ico", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
