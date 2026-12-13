"""Batch cost, labor, cost-plus markup, break-even and optional sale-price margin."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
from .common import cli, decimal, nonnegative, positive_int


def money(n):
    return n.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_cost(quantity, materials=0, consumables=0, labor=0, overhead=0, markup=30, sale_price=None):
    if type(quantity) is not int or quantity<=0:
        raise ValueError("Quantity must be positive integer")
    costs={k:money(decimal(v,nonnegative=True)) for k,v in
           (("materials",materials),("consumables",consumables),("labor",labor),("overhead",overhead))}
    rate=decimal(markup,nonnegative=True)
    total=sum(costs.values())
    unit=total/quantity
    target=unit*(1+rate/100)
    rounded_target=money(target)
    sale=money(decimal(sale_price,nonnegative=True)) if sale_price is not None else rounded_target
    revenue=sale*quantity
    result={"quantity":quantity,"batch_costs":{k:money(v) for k,v in costs.items()},
            "batch_cost":money(total),"unit_cost":money(unit),"markup_percent":rate,
            "target_sale_price_per_unit":rounded_target,"sale_price_per_unit":money(sale),
            "batch_revenue":money(revenue),"batch_profit_before_unlisted_costs":money(revenue-total),
            "actual_markup_percent":round((revenue-total)/total*100,4) if total else None,
            "gross_margin_percent":round((revenue-total)/revenue*100,4) if revenue else None,
            "notes":"All costs are batch totals in one currency, rounded to two decimal places before summing. Include waste, labor and overhead explicitly. Taxes, fees and unlisted costs are excluded; target unit price rounded to two decimal places."}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--quantity",required=True,type=positive_int)
    for name in ("materials","consumables","labor","overhead"):
        p.add_argument("--"+name,type=nonnegative,default=0,help="Total batch cost")
    p.add_argument("--markup",type=nonnegative,default=30)
    p.add_argument("--sale-price",type=nonnegative,help="Optional sale price per unit")
    cli(p,lambda a:calculate_cost(a.quantity,a.materials,a.consumables,a.labor,a.overhead,a.markup,a.sale_price))


if __name__=="__main__":
    main()
