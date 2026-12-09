import csv, io, json, unittest
from unittest.mock import Mock, patch
import requests
from greenspec.engine import *
from greenspec.advice import fallback, recommend, FALLBACK, MODEL
from greenspec.report import build_pdf

class EngineTests(unittest.TestCase):
    def test_material_count_and_data_quality(self):
        self.assertEqual(len(materials()),25)
        self.assertEqual(set(materials()),set(FALLBACK))
        for m in materials().values():
            with self.subTest(material=m.id):
                for k in ('carbon','energy','water'):
                    self.assertGreaterEqual(getattr(m,k+'_low'),0)
                    self.assertLessEqual(getattr(m,k+'_low'),getattr(m,k+'_high'))
                self.assertTrue(0<=m.recyclability_10<=10)
                self.assertTrue(all(0<=v<=100 for v in material_scores(m).values()))
    def test_weights_and_monotonicity(self):
        self.assertAlmostEqual(sum(WEIGHTS.values()),1)
        for k,points in ANCHORS.items():
            for x,y in points:self.assertAlmostEqual(normalize(x,k),y)
            self.assertEqual(normalize(points[-1][0]+100,k),0)
            vals=[normalize(i*points[-1][0]/100,k) for i in range(101)]
            self.assertTrue(all(x>=y for x,y in zip(vals,vals[1:])))
        self.assertAlmostEqual(normalize(1.5,'Carbon'),77.5)
    def test_bad_input(self):
        for invalid in ['', '   ', 'x'*101]:
            with self.assertRaises(ValueError):Product(invalid,'pet',PROCESSES[0],MARKETS[0],CATEGORIES[0])
        with self.assertRaises(ValueError):Product('Bottle','unknown',PROCESSES[0],MARKETS[0],CATEGORIES[0])
        with self.assertRaises(ValueError):normalize(-1,'Carbon')
    def test_ten_examples(self):
        self.assertEqual(len(examples()),10)
        for e in examples():
            with self.subTest(product=e['name']):
                p=Product(**e);r=assess(p)
                self.assertEqual(r,assess(p))
                self.assertTrue(0<=r['range'][0]<=r['overall']<=r['range'][1]<=100)
                self.assertEqual(set(r['metrics']),set(WEIGHTS))
                self.assertEqual(len(fallback(r)['alternatives']),2)
                self.assertTrue(all(x['url'].startswith('https://') for x in r['rules']))
                self.assertTrue(any(x['market']==p.market for x in r['rules']))
                self.assertTrue(build_pdf(r,fallback(r)).startswith(b'%PDF-'))
    def test_known_pet_score(self):
        r=assess(Product(**examples()[0]));self.assertEqual(r['overall'],58.2)
        self.assertEqual(r['metrics'],{'Carbon':50.0,'Recyclability':80,'Energy':37.2,'Water':67.5})
    def test_regulation_scope(self):
        p=Product(**examples()[0]);r=assess(p)
        self.assertTrue(any('Single-use' in x['title'] and x['relevance']=='Review' for x in r['rules']))
        p=Product('Steel chair','steel','Welding / assembly','UAE','Furniture / household')
        self.assertTrue(any('Single-use' in x['title'] and x['relevance']=='Check if relevant' for x in assess(p)['rules']))
    def test_score_independence_from_process_and_market(self):
        p=Product('A','pet',PROCESSES[0],'UAE',CATEGORIES[0]);q=Product('B','pet',PROCESSES[1],'European Union',CATEGORIES[1]);self.assertEqual(assess(p)['overall'],assess(q)['overall'])
    def test_sheet_export(self):
        rows=list(csv.DictReader(io.StringIO(database_csv())))
        self.assertEqual(len(rows),25)
        self.assertIn('carbon_score_10',rows[0]);self.assertIn('water_score_10',rows[0]);self.assertIn('reference_url',rows[0])

class RecommendationTests(unittest.TestCase):
    def setUp(self): self.result=assess(Product(**examples()[0]))
    def test_no_key_and_disabled(self):
        self.assertEqual(recommend(self.result)['mode'],'Curated fallback')
        fn=Mock();self.assertEqual(recommend(self.result,'dummy',enabled=False,request_fn=fn)['mode'],'Curated fallback');fn.assert_not_called()
    @patch('greenspec.advice._reserve',return_value=True)
    def test_success_with_mock_response(self,_):
        data={'alternatives':[{'material':'Recycled PET','why':'Uses recovered resin','tradeoff':'Verify food contact'},{'material':'Reusable glass','why':'Reduces single use','tradeoff':'Compare breakage'}],'process':'Reduce trim scrap'}
        resp=Mock();resp.json.return_value={'candidates':[{'content':{'parts':[{'text':json.dumps(data)}]}}]};fn=Mock(return_value=resp)
        a=recommend(self.result,'test-only',request_fn=fn);self.assertEqual(a['mode'],'Gemini AI');self.assertEqual(len(a['alternatives']),2);self.assertEqual(fn.call_count,1)
        args,kwargs=fn.call_args;self.assertIn(MODEL,args[0]);self.assertEqual(kwargs['headers']['x-goog-api-key'],'test-only');self.assertNotIn('test-only',str(kwargs['json']))
    @patch('greenspec.advice._reserve',return_value=True)
    def test_http_failure(self,_):
        fn=Mock(side_effect=requests.Timeout());a=recommend(self.result,'test-only',request_fn=fn);self.assertEqual(a['mode'],'Curated fallback');self.assertNotIn('test-only',str(a))
    @patch('greenspec.advice._reserve',return_value=True)
    def test_invalid_response(self,_):
        resp=Mock();resp.json.return_value={'candidates':[{'content':{'parts':[{'text':'{}'}]}}]};a=recommend(self.result,'test-only',request_fn=Mock(return_value=resp));self.assertEqual(a['mode'],'Curated fallback')
    @patch('greenspec.advice._reserve',return_value=False)
    def test_rate_cap(self,_):
        fn=Mock();a=recommend(self.result,'test-only',request_fn=fn);self.assertEqual(a['mode'],'Curated fallback');fn.assert_not_called()
    def test_pdf_escapes_input(self):
        p=Product('<test> & name','steel',PROCESSES[0],MARKETS[0],CATEGORIES[0],'<script>example</script>')
        r=assess(p);self.assertTrue(build_pdf(r,fallback(r)).startswith(b'%PDF-'))

if __name__=='__main__':unittest.main()
