"""Conservative rectangular roll/sheet layout, comparing homogeneous 0/90-degree orientations."""
import argparse
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from .common import cli, decimal, positive, nonnegative, positive_int


def floor(x):
    return int(x.to_integral_value(rounding=ROUND_FLOOR))


def ceil(x):
    return int(x.to_integral_value(rounding=ROUND_CEILING))


def optimize(roll_width, piece_width, piece_height, quantity, gap=0, side_margin=0, end_margin=0,
             segment_length=None, increment=None, rotate=False):
    W,w,h=(decimal(x,positive=True) for x in (roll_width,piece_width,piece_height))
    g,s,m=(decimal(x,nonnegative=True) for x in (gap,side_margin,end_margin))
    if type(quantity) is not int or quantity<=0:
        raise ValueError("Quantity must be positive integer")
    usable=W-2*s
    if usable<=0:
        raise ValueError("No usable width")
    L=decimal(segment_length,positive=True) if segment_length is not None else None
    inc=decimal(increment,positive=True) if increment is not None else None
    if L is not None and L<=2*m:
        raise ValueError("No usable segment length")
    if L is not None and inc is not None:
        raise ValueError("Use fixed segments or purchase increment, not both")
    candidates=[]
    for angle,x,y in [(0,w,h)]+([(90,h,w)] if rotate and w!=h else []):
        cols=floor((usable+g)/(x+g))
        if cols<1:
            continue
        rows=ceil(Decimal(quantity)/cols)
        required=2*m+rows*y+(rows-1)*g
        per_segment=segments=None
        if L is not None:
            available_rows=floor((L-2*m+g)/(y+g))
            if available_rows<1:
                continue
            per_segment=available_rows*cols
            segments=ceil(Decimal(quantity)/per_segment)
            bought=segments*L
            last_count=quantity-(segments-1)*per_segment
            last_rows=ceil(Decimal(last_count)/cols)
            used=(segments-1)*(2*m+available_rows*y+(available_rows-1)*g)+2*m+last_rows*y+(last_rows-1)*g
        else:
            bought=ceil(required/inc)*inc if inc else required
            used=required
        candidates.append({"rotation_degrees":angle,"columns":cols,"rows_total":rows,
                           "continuous_length":required,"used_length":used,"purchase_length":bought,
                           "pieces_per_segment":per_segment,"segments_to_purchase":segments,
                           "unused_purchase_length":bought-used,
                           "bounding_box_area":w*h*quantity,
                           "purchase_area_utilization_percent":round(w*h*quantity/(W*bought)*100,4)})
    if not candidates:
        raise ValueError("No allowed orientation fits the usable material")
    candidates.sort(key=lambda x:(x["purchase_length"],x["used_length"],x["rotation_degrees"]))
    return {"usable_width":usable,"quantity":quantity,"best":candidates[0],"alternatives":candidates,
            "limitations":["Same units throughout; rectangular bounding boxes only. No mixing orientations, irregular nesting or physical cutting validation.",
                           "Unused purchase length is not a guarantee of reusable offcut; add test/reject reserve separately."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--roll-width",required=True,type=positive)
    p.add_argument("--piece-width",required=True,type=positive)
    p.add_argument("--piece-height",required=True,type=positive)
    p.add_argument("--quantity",required=True,type=positive_int)
    p.add_argument("--gap",default=0,type=nonnegative)
    p.add_argument("--side-margin",default=0,type=nonnegative,help="Margin on each side")
    p.add_argument("--end-margin",default=0,type=nonnegative,help="Margin at each end")
    p.add_argument("--segment-length",type=positive,help="Fixed separate sheets/segments")
    p.add_argument("--purchase-increment",type=positive,help="Continuous roll purchase increment")
    p.add_argument("--rotate",action="store_true")
    cli(p,lambda a:optimize(a.roll_width,a.piece_width,a.piece_height,a.quantity,a.gap,a.side_margin,a.end_margin,a.segment_length,a.purchase_increment,a.rotate))


if __name__=="__main__":
    main()
