"""Synthetic demonstration only. No production imagery or actual customer data."""
from pathlib import Path
from PIL import Image, ImageDraw

def main():
    target=Path(__file__).with_name("pouch-demo.png")
    if target.exists():
        raise SystemExit("Refusing to overwrite existing fixture; remove it manually if desired.")
    im=Image.new("RGBA",(2363,1418),(0,0,0,0))
    draw=ImageDraw.Draw(im)
    draw.ellipse((300,250,2060,1168),fill=(95,140,117,255))
    draw.rectangle((950,450,1413,968),fill=(245,220,235,255))
    im.save(target)
    print(target.name)

if __name__=="__main__":
    main()
