"""Draw 61 ring images (0/60 to 60/60 of a lap) for DeltaApp's lap-progress ring."""
from PIL import Image, ImageDraw
S = 8                  # supersampling for smooth edges
SIZE = 96              # drawn at 96x96 in the app (ring centre 62,62 -> box from 14,14)
OUT = 192              # saved at 2x for crisp scaling
R_OUT, R_IN = 47, 41   # ring outer/inner radius in app pixels (box centre = 48)
for n in range(61):
    img = Image.new("RGBA", (SIZE*S, SIZE*S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if n > 0:
        c = SIZE * S / 2
        box = [c - R_OUT*S, c - R_OUT*S, c + R_OUT*S, c + R_OUT*S]
        d.arc(box, -90, -90 + 360 * n / 60, fill=(0, 230, 200, 255), width=(R_OUT - R_IN) * S)
    img.resize((OUT, OUT), Image.LANCZOS).save("rings/ring_{:02d}.png".format(n))
print("ok")
