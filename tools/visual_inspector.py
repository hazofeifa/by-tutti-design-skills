"""Local raster composition measurements and optional OCR candidates; not aesthetic scoring."""
import argparse
import io
import re
import shutil
import subprocess
import unicodedata
from collections import Counter
from PIL import Image, ImageChops
from .raster import load_rgba
from .common import emit

def color(value):
    if not isinstance(value,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",value):
        raise ValueError("Color must be #RRGGBB")
    return tuple(bytes.fromhex(value[1:]))

def normalized_text(value):
    return " ".join(unicodedata.normalize("NFC",value).split())

def foreground(im, background=None, tolerance=12, alpha_min=16):
    if type(tolerance) is not int or not 0<=tolerance<=255 or type(alpha_min) is not int or not 1<=alpha_min<=255:
        raise ValueError("Invalid threshold")
    alpha=im.getchannel("A")
    visible=alpha.point(lambda v:255 if v>=alpha_min else 0)
    if background is None:
        if alpha.getextrema()[0]==255:
            return None
        return visible
    rgb=color(background)
    composite=Image.alpha_composite(Image.new("RGBA",im.size,(*rgb,255)),im).convert("RGB")
    diff=ImageChops.difference(composite,Image.new("RGB",im.size,rgb))
    channels=diff.split()
    peak=ImageChops.lighter(ImageChops.lighter(channels[0],channels[1]),channels[2])
    return ImageChops.multiply(visible,peak.point(lambda v:255 if v>tolerance else 0))

def composition(im, background=None, tolerance=12, alpha_min=16):
    mask=foreground(im,background,tolerance,alpha_min)
    w,h=im.size
    result={"pixel_size":[w,h],"background":background,"tolerance":tolerance,"alpha_min":alpha_min,
            "method":"explicit-background color difference" if background else "alpha threshold",
            "limitations":"Foreground approximation only; not segmentation, saliency, composition quality, actual color or line-width measurement."}
    if mask is None:
        return {**result,"status":"BACKGROUND_REQUIRED"}
    count=mask.histogram()[255]
    if not count:
        return {**result,"status":"NO_FOREGROUND","foreground_pixels":0}
    x0,y0,x1,y1=mask.getbbox()
    # Axis projections give exact centroid of binary foreground pixel centers.
    xs=[mask.crop((x,0,x+1,h)).histogram()[255] for x in range(w)] if w<=4096 else None
    ys=[mask.crop((0,y,w,y+1)).histogram()[255] for y in range(h)] if h<=4096 else None
    cx=round(sum((i+.5)*v for i,v in enumerate(xs))/count/w,5) if xs is not None else None
    cy=round(sum((i+.5)*v for i,v in enumerate(ys))/count/h,5) if ys is not None else None
    quadrants={"top_left":(0,0,w//2,h//2),"top_right":(w//2,0,w,h//2),
               "bottom_left":(0,h//2,w//2,h),"bottom_right":(w//2,h//2,w,h)}
    masses={k:round(mask.crop(b).histogram()[255]/count*100,2) if b[0]<b[2] and b[1]<b[3] else 0 for k,b in quadrants.items()}
    # Palette is sampled uniformly from a bounded thumbnail, using nearest-neighbor to preserve selection.
    sample=im.copy()
    sample.thumbnail((256,256),Image.Resampling.NEAREST)
    sample_mask=mask.resize(sample.size,Image.Resampling.NEAREST)
    pixels=lambda image: image.get_flattened_data() if hasattr(image,"get_flattened_data") else image.getdata()
    bins=Counter((r//32*32+16,g//32*32+16,b//32*32+16) for (r,g,b,a),m in zip(pixels(sample),pixels(sample_mask)) if m)
    total=sum(bins.values())
    palette=[{"color":"#%02x%02x%02x"%rgb,"sample_percent":round(n/total*100,2)} for rgb,n in bins.most_common(8)] if total else []
    return {**result,"status":"MEASURED","foreground_pixels":count,"coverage_percent":round(count/(w*h)*100,4),
            "bbox_xyxy":[x0,y0,x1,y1],"margin_percent":{"left":round(x0/w*100,3),"right":round((w-x1)/w*100,3),"top":round(y0/h*100,3),"bottom":round((h-y1)/h*100,3)},
            "centroid_normalized_xy":[cx,cy],"quadrant_foreground_percent":masses,"sampled_color_bins":palette,
            "palette_sample_pixels":total}

def ocr(im,expected=None,language="eng",background="#ffffff",psm=6,runner=subprocess.run,box=None):
    if not isinstance(language,str) or not re.fullmatch(r"[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*",language):
        raise ValueError("Invalid OCR language")
    if psm not in (3,6,7,11,13):raise ValueError("Unsupported OCR page segmentation")
    rgb=color(background)
    if box is not None:
        if len(box)!=4 or any(type(v) is not int for v in box) or not (0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height):raise ValueError("OCR rectangle must be within artwork")
        im=im.crop(tuple(box))
    binary=shutil.which("tesseract")
    if not binary:return {"status":"NOT_CHECKED","reason":"Tesseract executable not available"}
    canvas=Image.alpha_composite(Image.new("RGBA",im.size,(*rgb,255)),im).convert("RGB")
    # Bound OCR input, retain aspect ratio; no text recovery claimed.
    canvas.thumbnail((3000,3000))
    buf=io.BytesIO(); canvas.save(buf,format="PNG")
    try:
        result=runner([binary,"stdin","stdout","-l",language,"--psm",str(psm)],input=buf.getvalue(),capture_output=True,timeout=40,check=False)
    except (OSError,subprocess.TimeoutExpired):
        return {"status":"NOT_CHECKED","reason":"OCR failed or timed out"}
    if result.returncode:
        return {"status":"NOT_CHECKED","reason":"Tesseract returned an error; check language packs"}
    text=result.stdout.decode("utf-8",errors="replace").strip()
    status="READ_CANDIDATE" if expected is None else "MATCH_CANDIDATE" if normalized_text(text)==normalized_text(expected) else "MISMATCH_CANDIDATE"
    return {"status":status,"recognized_text":text,"expected_text":expected,"language":language,"ocr_box_xyxy":box,
            "limitations":"OCR may misread decorative fonts and accents or omit text. Verify visually; no PASS is automatic."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("image");p.add_argument("--background");p.add_argument("--tolerance",type=int,default=12)
    p.add_argument("--alpha-min",type=int,default=16);p.add_argument("--ocr",action="store_true")
    p.add_argument("--expected-text");p.add_argument("--ocr-language",default="eng")
    p.add_argument("--ocr-background",default="#ffffff");p.add_argument("--psm",type=int,default=6)
    p.add_argument("--ocr-box",nargs=4,type=int,metavar=("X0","Y0","X1","Y1"))
    p.add_argument("--first-frame",action="store_true")
    a=p.parse_args()
    try:
        if (a.expected_text is not None or a.ocr_box is not None) and not a.ocr: raise ValueError("--expected-text and --ocr-box require --ocr")
        im,meta=load_rgba(a.image,allow_first_frame=a.first_frame)
        result={"composition":composition(im,a.background,a.tolerance,a.alpha_min),"metadata":meta,
                "ocr":ocr(im,a.expected_text,a.ocr_language,a.ocr_background,a.psm,box=a.ocr_box) if a.ocr else {"status":"NOT_CHECKED","reason":"Not requested"},
                "production_approved":False}
        emit(result)
    except (ValueError,OSError) as exc:p.exit(2,f"Error: {exc}\n")

if __name__=="__main__":main()
