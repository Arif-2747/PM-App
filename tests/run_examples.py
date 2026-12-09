"""Generate actual offline assessment outputs, not fabricated UI or live-API test claims.
Run from repo root: python -m tests.run_examples
"""
import csv
from pathlib import Path
from greenspec.engine import examples, Product, assess, database_csv
from greenspec.advice import recommend
from greenspec.report import build_pdf

ROOT=Path(__file__).resolve().parent.parent
out=[]
for i,e in enumerate(examples()):
    r=assess(Product(**e));a=recommend(r,enabled=False);pdf=build_pdf(r,a)
    checks=(0<=r['overall']<=100 and len(r['metrics'])==4 and len(a['alternatives'])==2 and bool(r['rules']) and pdf.startswith(b'%PDF-'))
    out.append({'product':e['name'],'material':r['material']['material'],'manufacturing_process':e['process'],'market':e['market'],'category':e['category'],'carbon_score_100':r['metrics']['Carbon'],'recyclability_score_100':r['metrics']['Recyclability'],'energy_score_100':r['metrics']['Energy'],'water_score_100':r['metrics']['Water'],'overall_100':r['overall'],'range_low':r['range'][0],'range_high':r['range'][1],'recommendation_mode':a['mode'],'alternative_1':a['alternatives'][0]['material'],'alternative_2':a['alternatives'][1]['material'],'rule_count':len(r['rules']),'pdf_bytes':len(pdf),'offline_engine_check':'PASS' if checks else 'FAIL'})
    if i==0:(ROOT/'examples/sample-report.pdf').write_bytes(pdf)
with (ROOT/'examples/assessment-test-results.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
(ROOT/'data/GreenSpec_Materials_Database.csv').write_text(database_csv(),encoding='utf-8')
print(f'{sum(x["offline_engine_check"]=="PASS" for x in out)}/{len(out)} example engine checks passed.')
