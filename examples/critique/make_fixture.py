"""Generate fictional artwork; no customer assets. Usage: python make_fixture.py OUTPUT_DIR."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for name,box in (("first.png",(0,25,49,74)),("second.png",(25,25,74,74))):
        path=args.output/name
        with path.open("xb") as file:
            im=Image.new("RGBA",(100,100))
            ImageDraw.Draw(im).rectangle(box,fill=(100,45,140,255))
            im.save(file,format="PNG")

if __name__=="__main__":main()
