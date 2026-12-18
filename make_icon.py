"""Generate the matching SecurePass Island Edition icon (all sizes)."""
from PIL import Image, ImageDraw

SIZE = 256
SCALE = 4
W = SIZE * SCALE
im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(im)

def s(x): return round(x * SCALE)

# Rounded midnight tile and a restrained lavender outline.
d.rounded_rectangle((s(9), s(9), s(247), s(247)), radius=s(65),
                    fill="#15112E", outline="#6B509E", width=s(3))
d.rounded_rectangle((s(19), s(19), s(237), s(237)), radius=s(57),
                    outline="#34274F", width=s(2))

# Thick anti-aliased shackle with a strong silhouette at 16 px.
d.arc((s(78), s(51), s(178), s(165)), start=0, end=180,
      fill="#C5A5FF", width=s(21))
d.line((s(78), s(108), s(78), s(150)), fill="#C5A5FF", width=s(21))
d.line((s(178), s(108), s(178), s(150)), fill="#C5A5FF", width=s(21))

# Soft purple lock body and inset highlight.
d.rounded_rectangle((s(55), s(125), s(201), s(213)), radius=s(25),
                    fill="#38265F", outline="#C5A5FF", width=s(9))
d.line((s(79), s(137), s(175), s(137)), fill="#7350B2", width=s(3))
d.ellipse((s(116), s(151), s(140), s(175)), fill="#F0E7FF")
d.rounded_rectangle((s(123), s(166), s(133), s(192)),
                    radius=s(5), fill="#F0E7FF")

im = im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
im.save("SecurePass.ico", sizes=[
    (16, 16), (24, 24), (32, 32), (48, 48),
    (64, 64), (128, 128), (256, 256)
])
im.save("SecurePass-icon.png")
print("Generated SecurePass.ico and SecurePass-icon.png")
