"""Mass-basis and costing utilities. These are arithmetic, not safety advice."""
from decimal import Decimal,InvalidOperation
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
def get(h,p,a):
    if p=="/calculators":
        body='<h1>Professional calculator library</h1><p>'+e(NOTE)+'</p><div class="grid">'+''.join('<a class="tile" href="/calculators/'+k+'">'+e(v[0])+'</a>' for k,v in TOOLS.items())+'</div>'
        h.reply(200,shell("Professional calculator library",NOTE,p,body));return True
    if not p.startswith(("/calculators/","/api/v1/calculate/")):return False
    key=p.split("/")[-1];api=p.startswith("/api/")
    if key not in TOOLS:h.reply(404,"Not found","text/plain");return True
    title,defaults=TOOLS[key];values={k:a.get(k,[str(v)])[0][:40] for k,v in defaults.items()}
    output=None;error=None
    if a or api:
        try:output={k:str(v.quantize(Decimal("0.0001"))) for k,v in calc(key,values).items()}
        except (ValueError,ArithmeticError,KeyError):error="Enter valid values within the calculation range."
    if api:h.reply(400 if error else 200,json_safe({"tool":key,"result":output,"error":error,"limitations":NOTE}),"application/json");return True
    body='<h1>'+e(title)+'</h1><p>'+e(NOTE)+'</p><form method="get">'+''.join('<label>'+e(k.replace("_"," "))+'<input inputmode="decimal" name="'+e(k)+'" value="'+e(v)+'" required></label>' for k,v in values.items())+'<button>Calculate</button></form>'
    if output:body+='<aside><h2>Results</h2>'+''.join('<p>'+e(k.replace("_"," "))+': '+e(v)+'</p>' for k,v in output.items())+'</aside>'
    if error:body+='<p>'+e(error)+'</p>'
    body+='<p><a href="/calculators">All calculators</a></p>'
    h.reply(200,shell(title,NOTE,p,body,bool(a)));return True
