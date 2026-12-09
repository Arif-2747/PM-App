"""Deterministic, auditable screening model; no AI dependency."""
from dataclasses import dataclass, asdict
from pathlib import Path
from functools import lru_cache
import csv, json, math, io

DATA=Path(__file__).resolve().parent.parent/'data'
SOURCE='https://www.ansys.com/content/dam/amp/2021/august/webpage-requests/education-resources-dam-upload-batch-2/material-property-data-for-eng-materials-BOKENGEN21.pdf'
RECYCLE_SOURCE='https://www.epa.gov/recycle/how-do-i-recycle-common-recyclables'
WEIGHTS={'Carbon':.40,'Recyclability':.30,'Energy':.20,'Water':.10}
# Fixed pedagogical anchors (not ISO or industry threshold values).
ANCHORS={'Carbon':[(0,100),(.25,95),(1,85),(2,70),(4,50),(8,25),(15,0)],
         'Energy':[(0,100),(5,95),(15,85),(30,70),(60,50),(100,30),(220,0)],
         'Water':[(0,100),(20,95),(60,80),(150,65),(400,45),(1000,20),(2000,0)]}
PROCESSES=['Injection moulding','Blow moulding','Extrusion / drawing','Sheet forming','Casting / forming','Welding / assembly','Machining / cutting','Cutting / folding','Thermoforming','Additive manufacturing','Other / unknown']
CATEGORIES=['Packaging / food service','Furniture / household','Construction','Electrical / electronics','Textiles / accessories','General product']
MARKETS=['UAE','European Union','International']
@dataclass(frozen=True)
class Material:
    id:str; material:str; category:str
    energy_low:float; energy_high:float; carbon_low:float; carbon_high:float
    water_low:float; water_high:float; recyclability_10:int; source_page:int; notes:str
    def midpoint(self, metric):
        return (getattr(self,metric+'_low')+getattr(self,metric+'_high'))/2
@dataclass(frozen=True)
class Product:
    name:str; material_id:str; process:str; market:str; category:str; description:str=''
    def __post_init__(self):
        if not self.name.strip() or len(self.name)>100: raise ValueError('Enter a product name of 1–100 characters.')
        if self.material_id not in materials(): raise ValueError('Choose a listed material.')
        if self.process not in PROCESSES or self.market not in MARKETS or self.category not in CATEGORIES: raise ValueError('Choose a valid process, market and product category.')
        if len(self.description)>600: raise ValueError('Description must be at most 600 characters.')
@lru_cache(maxsize=1)
def materials():
    out={}
    with (DATA/'materials.csv').open(encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            for k in ['energy_low','energy_high','carbon_low','carbon_high','water_low','water_high']:r[k]=float(r[k])
            for k in ['recyclability_10','source_page']:r[k]=int(r[k])
            m=Material(**r);out[m.id]=m
    return out
@lru_cache(maxsize=1)
def regulations():return json.loads((DATA/'regulations.json').read_text(encoding='utf-8'))
def examples():return json.loads((DATA/'examples.json').read_text(encoding='utf-8'))
def normalize(value,metric):
    if not math.isfinite(value) or value<0:raise ValueError('Metric must be finite and non-negative')
    points=ANCHORS[metric]
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        if value<=x1:return y0+(value-x0)*(y1-y0)/(x1-x0)
    return 0.0
def material_scores(m,side='mid'):
    vals={}
    for metric in ('Carbon','Energy','Water'):
        x=m.midpoint(metric.lower()) if side=='mid' else getattr(m,metric.lower()+'_'+side)
        vals[metric]=normalize(x,metric)
    vals['Recyclability']=m.recyclability_10*10
    return {k:vals[k] for k in WEIGHTS}
def weighted(scores):return sum(scores[k]*w for k,w in WEIGHTS.items())
def band(score):
    return 'Strong screening result' if score>=80 else 'Promising' if score>=65 else 'Improvement opportunity' if score>=45 else 'High redesign priority'
def screen_rules(product):
    result=[]
    for market in ([product.market,'International'] if product.market!='International' else ['International']):
        for rule in regulations()[market]:
            # Show all market entries, identify likely relevance rather than claiming legal applicability.
            relevance='Review' if rule['scope']=='All' or product.category==rule['scope'] else 'Check if relevant'
            result.append(dict(rule,market=market,relevance=relevance))
    return result
def assess(product):
    m=materials()[product.material_id]; scores=material_scores(m)
    score=weighted(scores)
    return {'product':asdict(product),'material':asdict(m),'metrics':{k:round(v,1) for k,v in scores.items()},'overall':round(score,1),'range':[round(weighted(material_scores(m,'high')),1),round(weighted(material_scores(m,'low')),1)],'band':band(score),'rules':screen_rules(product)}
def database_rows():
    out=[]
    for m in materials().values():
        d=asdict(m);s=material_scores(m)
        d.update({f'{k.lower()}_score_10':round(v/10,2) for k,v in s.items()})
        d.update({'carbon_kg_per_kg':m.midpoint('carbon'),'energy_mj_per_kg':m.midpoint('energy'),'water_l_per_kg':m.midpoint('water'),'overall_100':round(weighted(s),1),'reference_url':SOURCE,'recycling_guidance_url':RECYCLE_SOURCE})
        out.append(d)
    return out
def database_csv():
    rows=database_rows();f=io.StringIO();w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);return f.getvalue()
