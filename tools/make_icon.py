import math
from PIL import Image, ImageDraw
S = 1024
def star(d, cx, cy, r, color):
    pts = []  # quatro pontas com lados côncavos
    for i in range(160):
        a = 2*math.pi*i/160; c, s = math.cos(a), math.sin(a)
        pts.append((cx + r*math.copysign(abs(c)**3, c), cy + r*math.copysign(abs(s)**3, s)))
    d.polygon(pts, fill=color)
im = Image.new("RGBA", (S, S)); d = ImageDraw.Draw(im)
d.rounded_rectangle((32, 32, 992, 992), 220, fill="#09080F")
orbit = Image.new("RGBA", (S, S)); ImageDraw.Draw(orbit).arc((112, 332, 912, 692), -25, 205, fill="#B69AFF", width=38)
im.alpha_composite(orbit.rotate(24, resample=Image.BICUBIC, center=(512, 512)))
d = ImageDraw.Draw(im); star(d, 512, 512, 350, "#8957E5"); star(d, 512, 512, 140, "#B69AFF")
im.resize((256, 256), Image.LANCZOS).save("assets/icon.ico", sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
im.resize((512, 512), Image.LANCZOS).save("assets/icon.png")
