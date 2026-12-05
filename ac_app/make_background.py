from PIL import Image, ImageDraw, ImageFont
S = 4
W, H = 380, 130
F = "/usr/share/fonts/truetype/dejavu/"
def font(name, size): return ImageFont.truetype(F + name, size * S)
def ctext(d, x, y, text, fnt, fill):           # text centred on x
    w = d.textlength(text, font=fnt); d.text((x*S - w/2, y*S), text, font=fnt, fill=fill)

BAR_X0, BAR_X1, BAR_Y0, BAR_Y1 = 142, 344, 74, 85      # outer track, inside the pill curve
BAR_MID = (BAR_X0 + BAR_X1) / 2                          # 248

def base():
    img = Image.new("RGBA", (W*S, H*S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1, r = 62, 14, 372, 94, 40
    pill = Image.new("RGBA", img.size, (0,0,0,0)); pd = ImageDraw.Draw(pill)
    for y in range(y0*S, y1*S):
        t = (y - y0*S) / ((y1-y0)*S); c = int(34 - 20*t)
        pd.line([(x0*S, y), (x1*S, y)], fill=(c, c, c+2, 235))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([x0*S, y0*S, x1*S, y1*S], r*S, fill=255)
    img.paste(pill, (0,0), mask)
    d.rounded_rectangle([x0*S, y0*S, x1*S, y1*S], r*S, outline=(70,70,74,255), width=S)
    # bottom info pill
    d.rounded_rectangle([112*S, 98*S, 362*S, 124*S], 13*S, fill=(12,12,13,235), outline=(150,150,155,255), width=2*S)
    d.ellipse([122*S, 105*S, 134*S, 117*S], fill=(170,170,175,255))
    d.text((142*S, 103*S), "BEST", font=font("DejaVuSans-Bold.ttf", 12), fill=(235,235,235,255))
    d.text((252*S, 103*S), "LAST", font=font("DejaVuSans-Bold.ttf", 12), fill=(235,235,235,255))
    # circle badge with ring track and white centre
    cx, cy, R = 62, 62, 52
    d.ellipse([(cx-R)*S, (cy-R)*S, (cx+R)*S, (cy+R)*S], fill=(22,22,24,255), outline=(70,70,74,255), width=S)
    d.arc([(cx-44)*S, (cy-44)*S, (cx+44)*S, (cy+44)*S], 0, 360, fill=(80,80,84,255), width=6*S)
    d.ellipse([(cx-36)*S, (cy-36)*S, (cx+36)*S, (cy+36)*S], fill=(240,240,240,255))
    ctext(d, cx, 34, "LAP", font("DejaVuSans-Bold.ttf", 11), (60,60,64,255))
    # DELTA label centred over the bar, and the bar track
    d.text((146*S, 46*S), "DELTA", font=font("DejaVuSans-Bold.ttf", 12), fill=(200,200,205,255))
    d.rounded_rectangle([BAR_X0*S, BAR_Y0*S, BAR_X1*S, BAR_Y1*S], 6*S, fill=(45,45,48,255), outline=(75,75,80,255), width=S)
    return img

bg = base()
bg.resize((W*2, H*2), Image.LANCZOS).save("background.png")

def mock(DELTA, lap, prog):
    COL = (60,235,120,255) if DELTA <= 0 else (240,70,70,255)
    DTEXT = "{:+.2f}".format(DELTA)
    m = bg.copy(); d = ImageDraw.Draw(m)
    cx, cy = 62, 62
    d.arc([(cx-44)*S, (cy-44)*S, (cx+44)*S, (cy+44)*S], -90, -90 + 360*prog, fill=(0,230,200,255), width=6*S)
    ctext(d, cx, 44, str(lap), font("DejaVuSans-Bold.ttf", 34), (20,20,22,255))
    ctext(d, BAR_MID, 30, DTEXT, font("DejaVuSans-Bold.ttf", 32), COL)
    INSET = 3
    HALF = (BAR_X1 - BAR_X0) / 2 - INSET          # longest the fill may be: 105 px
    frac = max(-1, min(1, DELTA / 1.0))           # 1 s = full bar
    length = abs(frac) * HALF
    x_a, x_b = (BAR_MID, BAR_MID + length) if DELTA > 0 else (BAR_MID - length, BAR_MID)
    if length > 1:
        d.rounded_rectangle([x_a*S, (BAR_Y0+INSET)*S, x_b*S, (BAR_Y1-INSET)*S], 3*S, fill=COL)
    d.line([(BAR_MID*S, (BAR_Y0-3)*S), (BAR_MID*S, (BAR_Y1+3)*S)], fill=(220,220,225,255), width=2*S)
    d.text((180*S, 103*S), "1:24.002", font=font("DejaVuSans.ttf", 12), fill=(235,235,235,255))
    d.text((290*S, 103*S), "1:24.615", font=font("DejaVuSans.ttf", 12), fill=(235,235,235,255))
    return m.resize((W*2, H*2), Image.LANCZOS)

a = mock(-0.34, 7, 0.62); b = mock(1.25, 8, 0.35)
out = Image.new("RGBA", (a.width, a.height*2 + 20), (60, 90, 70, 255))
out.alpha_composite(a, (0, 0)); out.alpha_composite(b, (0, a.height + 20)); out.save("mockup.png")
print("ok")
