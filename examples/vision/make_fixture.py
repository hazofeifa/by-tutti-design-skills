"""Generate synthetic art for local visual inspection; no existing files overwritten."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

directory=Path(__file__).parent
path=directory/"demo.png"
if path.exists():raise SystemExit("Refusing to overwrite demo.png")
im=Image.new("RGBA",(800,500),(0,0,0,0))
draw=ImageDraw.Draw(im)
draw.rounded_rectangle((60,80,285,300),radius=32,fill="#bca4d8")
draw.rounded_rectangle((100,100,245,260),radius=32,fill="#eedff1")
try:font=ImageFont.truetype("DejaVuSans.ttf",86)
except OSError:font=ImageFont.load_default(size=86)
draw.text((340,165),"Ada",font=font,fill="#542c77")
draw.ellipse((240,325,260,345),fill="#bca4d8")
draw.ellipse((510,325,530,345),fill="#bca4d8")
im.save(path)
