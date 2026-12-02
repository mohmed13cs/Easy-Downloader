"""Renders Easy Downloader icons: emerald arrow + line on dark rounded square."""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Easy Downloader Extension")
EMERALD = (16, 185, 129, 255)

def render(size):
    S = size * 8
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = int(S * 0.26)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=r, fill=(18, 20, 26, 255))
    bw = max(2, int(S * 0.035))
    d.rounded_rectangle((bw // 2, bw // 2, S - 1 - bw // 2, S - 1 - bw // 2),
                        radius=r, outline=(16, 185, 129, 110), width=bw)
    w = int(S * 0.09)

    def line(p, q):
        d.line([(p[0] * S, p[1] * S), (q[0] * S, q[1] * S)], fill=EMERALD, width=w)
        for x, y in (p, q):
            d.ellipse((x * S - w / 2, y * S - w / 2, x * S + w / 2, y * S + w / 2), fill=EMERALD)

    line((0.5, 0.2), (0.5, 0.6))
    line((0.5, 0.6), (0.31, 0.41))
    line((0.5, 0.6), (0.69, 0.41))
    line((0.27, 0.8), (0.73, 0.8))
    return img.resize((size, size), Image.LANCZOS)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for s in (16, 32, 48, 128):
        render(s).save(os.path.join(OUT, f"icon{s}.png"))
    render(256).save(os.path.join(HERE, "app.ico"),
                     sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icons done")
