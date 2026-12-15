"""Mass-basis and costing utilities. These are arithmetic, not safety advice."""
import re
from decimal import Decimal
from server import e,shell,json_safe
def D(v):
    n=Decimal(str(v))
    if not n.is_finite() or n<0 or n>Decimal("1000000000"):raise ValueError("Invalid nonnegative input")
    return n
def positive(v):
    n=D(v)
    if n<=0:raise ValueError("Positive quantity required")
    return n
def pct(v):
    n=D(v)
    if n>100:raise ValueError("Percentage must be 0–100")
    return n/100
def calc(tool,raw):
    x={k:D(v) for k,v in raw.items()}
    if tool=="finished-load":
        m=positive(x["finished_g"]);f=m*pct(x["percent"]);return {"fragrance_g":f,"base_g":m-f}
    if tool=="wax-load":
        m=positive(x["wax_g"]);f=m*pct(x["percent_of_wax"]);return {"fragrance_g":f,"finished_g":m+f,"percent_of_finished":100*f/(m+f)}
    if tool=="stock-dilution":
        m=positive(x["final_g"]);s=pct(x["stock_percent"]);t=pct(x["target_percent"])
        if s<=0 or t>s:raise ValueError("Target must not exceed stock strength; stock must be positive")
        v=m*t/s;return {"stock_g":v,"diluent_g":m-v}
    if tool=="mass-volume":
        g=D(x["mass_g"]);rho=positive(x["density_g_ml"]);return {"volume_ml":g/rho}
    if tool=="volume-mass":
        return {"mass_g":D(x["volume_ml"])*positive(x["density_g_ml"])}
    if tool=="bottle-cost":
        g=positive(x["finished_g"]);f=g*pct(x["percent"]);return {"fragrance_cost":f*x["fragrance_per_kg"]/1000,"base_cost":(g-f)*x["base_per_kg"]/1000,"total_cost":f*x["fragrance_per_kg"]/1000+(g-f)*x["base_per_kg"]/1000+x["packaging_cost"]+x["other_cost"]}
    if tool=="unit-price":
        return {"price_per_kg":x["price"]*1000/positive(x["mass_g"])}
    if tool=="landed-cost":
        goods=x["goods"];freight=x["freight"];insurance=x["insurance"];duty=(goods+freight+insurance)*pct(x["duty_percent"]);tax=(goods+freight+insurance+duty)*pct(x["tax_percent"]);total=goods+freight+insurance+duty+tax+x["fees"]
        return {"illustrative_duty":duty,"illustrative_tax":tax,"landed_total":total,"landed_per_kg":total/positive(x["mass_kg"])}
    if tool=="sample-plan":
        count=positive(x["samples"])
        if count!=count.to_integral_value():raise ValueError("Whole sample count required")
        g=positive(x["grams_per_sample"]);loss=pct(x["extra_percent"]);return {"total_prepared_g":count*g*(1+loss),"fragrance_g":count*g*(1+loss)*pct(x["percent"])}
    if tool=="batch-scale":
        return {"scaled_ingredient_g":x["original_ingredient_g"]*positive(x["target_batch_g"])/positive(x["original_batch_g"])}
    if tool=="margin-price":
        cost=x["cost"];margin=pct(x["gross_margin_percent"])
        if margin>=1:raise ValueError("Gross margin must be below 100%")
        return {"selling_price":cost/(1-margin),"gross_profit":cost/(1-margin)-cost}
    if tool=="blend-ratio":
        m=positive(x["total_g"]);a=positive(x["part_a"]);b=positive(x["part_b"]);return {"component_a_g":m*a/(a+b),"component_b_g":m*b/(a+b)}
    raise ValueError("Unknown calculator")
TOOLS={
 "finished-load":("Fragrance load by finished mass",{"finished_g":1000,"percent":10}),
 "wax-load":("Candle fragrance relative to wax",{"wax_g":1000,"percent_of_wax":8}),
 "stock-dilution":("Stock solution dilution",{"final_g":100,"stock_percent":50,"target_percent":10}),
 "mass-volume":("Mass to volume using measured density",{"mass_g":100,"density_g_ml":1}),
 "volume-mass":("Volume to mass using measured density",{"volume_ml":100,"density_g_ml":1}),
 "bottle-cost":("Finished product costing",{"finished_g":50,"percent":10,"fragrance_per_kg":100,"base_per_kg":10,"packaging_cost":2,"other_cost":1}),
 "unit-price":("Wholesale price per kilogram",{"price":25,"mass_g":100}),
 "landed-cost":("Illustrative landed cost",{"goods":100,"freight":10,"insurance":0,"duty_percent":5,"tax_percent":5,"fees":0,"mass_kg":1}),
 "sample-plan":("Sample and trial planning",{"samples":10,"grams_per_sample":20,"extra_percent":5,"percent":10}),
 "batch-scale":("Scale a formulation ingredient",{"original_ingredient_g":5,"original_batch_g":100,"target_batch_g":1000}),
 "margin-price":("Price from target gross margin",{"cost":100,"gross_margin_percent":20}),
 "blend-ratio":("Two-component blend proportions",{"total_g":100,"part_a":1,"part_b":2})
}
NOTE="Illustrative arithmetic only. Percentages by mass; do not assume 1 ml = 1 g. Inputs are not recommended safe concentrations. Check mixture-specific safety documents and actual costs. Landed-cost tax base is illustrative; local customs and tax rules vary. All currency inputs must use the same currency."
DESCRIPTIONS = {
    "finished-load": "Calculate grams of fragrance and base from the final batch weight and fragrance percentage.",
    "wax-load": "Calculate fragrance weight, finished candle weight and finished percentage from the mass of wax.",
    "stock-dilution": "Find the stock solution and diluent weights for a target concentration and final mass.",
    "mass-volume": "Convert grams to millilitres using your measured density in grams per millilitre.",
    "volume-mass": "Convert millilitres to grams using your measured density in grams per millilitre.",
    "bottle-cost": "Estimate fragrance, base and packaging costs for a finished bottle in a single currency.",
    "unit-price": "Compare fragrance oil quotations on the same price per kilogram using net mass in grams.",
    "landed-cost": "Estimate total landed cost and cost per kilogram including freight, fees and illustrative taxes.",
    "sample-plan": "Plan total preparation and fragrance mass for a set of samples with a chosen allowance for losses.",
    "batch-scale": "Scale one ingredient weight from an original batch mass to a target batch mass.",
    "margin-price": "Find selling price and gross profit from a cost and target gross margin percentage.",
    "blend-ratio": "Split a total blend weight in grams between two components using positive ratio parts.",
}
LIBRARY = "Calculate fragrance load, dilution, mass, volume, sample quantities, costs and gross margin with 12 tools."
POSITIVE = {"finished_g", "wax_g", "final_g", "density_g_ml", "mass_kg", "samples",
            "grams_per_sample", "original_batch_g", "target_batch_g", "total_g", "part_a", "part_b", "stock_percent"}


def limits(tool, name):
    positive_only = name in POSITIVE or (tool == "unit-price" and name == "mass_g")
    return {"type": "integer" if name == "samples" else "number",
            ("exclusiveMinimum" if positive_only else "minimum"): 0,
            ("exclusiveMaximum" if name == "gross_margin_percent" else "maximum"):
                100 if "percent" in name else 10**9}


def evaluate(tool, args):
    expected = TOOLS[tool][1]
    extra = set(args) - expected.keys()
    if extra:
        raise ValueError("Unknown field " + sorted(extra)[0][:80])
    values = {}
    for name in expected:
        entries = args.get(name, [])
        if len(entries) != 1:
            raise ValueError("Supply exactly one value for " + name)
        raw = entries[0].strip()
        if len(raw) > 40 or not re.fullmatch(r"(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+)(?:[eE][+-]?[0-9]{1,2})?", raw):
            raise ValueError("Invalid decimal for " + name)
        n = Decimal(raw)
        rules = limits(tool, name)
        if (n > rules.get("maximum", 10**9) or
            ("exclusiveMaximum" in rules and n >= rules["exclusiveMaximum"]) or
            ("exclusiveMinimum" in rules and n <= 0) or
            (rules["type"] == "integer" and n != n.to_integral_value())):
            raise ValueError("Out of range for " + name)
        values[name] = n
    if tool == "stock-dilution" and values["target_percent"] > values["stock_percent"]:
        raise ValueError("target_percent cannot exceed stock_percent")
    return {k: str(v.quantize(Decimal("0.0001"))) for k,v in calc(tool, values).items()}


def get(h,p,a):
    if p == "/calculators":
        body = '<h1>Professional calculator library</h1><p>'+e(NOTE)+'</p><div class="grid">'
        for slug,(title,_) in TOOLS.items():
            body += f'<a class="tile" href="/calculators/{slug}"><h2>{e(title)}</h2><p>{e(DESCRIPTIONS[slug])}</p></a>'
        h.reply(200,shell("Professional calculator library",LIBRARY,p,body+"</div>"))
        return True
    api = p.startswith("/api/")
    prefix = "/api/v1/calculate/" if api else "/calculators/"
    if not p.startswith(prefix):
        return False
    key = p[len(prefix):]
    if key not in TOOLS:
        h.reply(404, json_safe({"error":"Unknown calculator"}), "application/json") if api else h.reply(404,"Calculator not found","text/plain")
        return True
    title, defaults = TOOLS[key]
    args = a if api else {k:v for k,v in a.items() if not k.startswith("utm_")}
    output = error = None
    if api or args:
        try:
            output = evaluate(key,args)
        except ValueError as exc:
            error = str(exc)
        except ArithmeticError:
            error = "Values exceed the supported calculation range."
    if api:
        h.reply(400 if error else 200,json_safe({"tool":key,"result":output,"error":error,"limitations":NOTE}),"application/json")
        return True
    body = f'<h1>{e(title)}</h1><p>{e(DESCRIPTIONS[key])}</p><p>{e(NOTE)}</p>'
    if error:
        body += f'<p role="alert">{e(error)}</p>'
    body += '<form method="get">'
    for k, example in defaults.items():
        value = args.get(k, [""])[0][:40] if args else str(example)
        body += f'<label>{e(k.replace("_"," "))}<input inputmode="decimal" name="{k}" maxlength="40" value="{e(value)}" required></label>'
    body += '<button>Calculate</button></form>'
    if output:
        body += '<aside><h2>Results</h2>'+''.join('<p>'+e(k.replace("_"," "))+': '+e(v)+'</p>' for k,v in output.items())+'</aside>'
    body += '<p><a href="/calculators">All calculators</a></p>'
    h.reply(400 if error else 200,shell(title,DESCRIPTIONS[key],p,body,bool(args)))
    return True
