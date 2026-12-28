"""Meaningful regression checks for scientific and editorial safeguards."""
import copy
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import models
import pipeline
import reports

class Models(unittest.TestCase):
    def test_exponential_recovery_and_validation(self):
        points=[{'year':2000+i,'value':2**i} for i in range(20)]
        analysis=models.analyze(points,[0,None])
        self.assertEqual(analysis['forecast']['selected'],'exponential')
        self.assertAlmostEqual(analysis['growth']['doubling_years'],1)
        self.assertLess(analysis['forecast']['candidates'][2]['mae'],1e-5)
        self.assertIsNone(analysis['forecast']['points'][0]['interval'])
    def test_sparse_and_nonpositive_growth(self):
        self.assertIsNone(models.analyze([{'year':2020,'value':1},{'year':2024,'value':2}],[0,None])['forecast'])
        self.assertIsNone(models.growth([{'year':2020,'value':0},{'year':2024,'value':2}])['cagr_percent'])
        self.assertIsNone(models.growth([{'year':2020,'value':4},{'year':2024,'value':2}])['doubling_years'])
    def test_percent_never_exceeds_physical_bounds(self):
        points=[{'year':2000+i,'value':5+4*i} for i in range(20)]
        a=models.analyze(points,[0,100])
        for p in a['forecast']['points']:
            self.assertTrue(0<=p['value']<=100)
            self.assertTrue(all(0<=v<=100 for v in p['scenarios'].values()))
    def test_saturation_requires_declared_ceiling(self):
        points=[{'year':2000+i,'value':i+1} for i in range(10)]
        for kind in ('logistic','gompertz'):
            with self.assertRaises(ValueError):models.fit(points,kind,[0,None])
    def test_no_horizon_beyond_twice_sample_span(self):
        points=[{'year':2000+i,'value':i+1} for i in range(8)]
        a=models.analyze(points,[0,None])['forecast']
        self.assertIsNone(a['targets']['2050'])
        self.assertEqual(a['max_projection_year'],2021)
    def test_risk_not_positive_progress(self):
        ms=[{'id':'a','group':'Energy','observations':[{'year':2015,'value':1},{'year':2020,'value':2}]},{'id':'risk','group':'Societal risk','observations':[{'year':2015,'value':1},{'year':2020,'value':100000}]}]
        a=models.composite(ms,['Energy','Societal risk'])
        self.assertAlmostEqual(a['rows'][-1]['value'],200)
        self.assertNotIn('risk',[c['metric'] for c in a['rows'][-1]['contributions']])

class Data(unittest.TestCase):
    def setUp(self):self.metric={'id':'test','unit':'%','bounds':[0,100]}
    def test_invalid_import_rejected(self):
        for value in (float('nan'),float('inf'),101,-1,True):
            with self.assertRaises(ValueError):pipeline.validate_points(self.metric,[{'year':2020,'value':value,'source_url':'https://example.org'}])
        with self.assertRaises(ValueError):pipeline.validate_points(self.metric,[{'year':2020,'value':1,'source_url':'javascript:alert(1)'}])
    def test_unregistered_hosts_fail_before_fetch(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):pipeline.Fetcher(tmp).get('https://localhost/admin')
    def test_raw_source_units_validated(self):
        metric={'indicator':'X','bounds':[0,100]}
        bad=[{'pages':1},[{'indicator':{'id':'X'},'countryiso3code':'WLD','date':'2020','value':123456}]]
        with self.assertRaises(ValueError):pipeline.worldbank_points(metric,json.dumps(bad).encode())
    def test_publication_discovery_rejects_future_and_malformed_dates(self):
        from datetime import date
        today=date.today()
        items=[{'DOI':'10.1/ok','title':['Valid title'],'published':{'date-parts':[[today.year,today.month,today.day]]}}, {'DOI':'10.1/future','title':['Future title'],'published':{'date-parts':[[today.year+1,1,1]]}}, {'DOI':'10.1/bad','title':['Invalid date'],'published':{'date-parts':[[today.year,99,1]]}}]
        class FakeFetcher:
            def get(self,url):
                self.url=url
                return json.dumps({'message':{'items':items}}).encode(),{'retrieved_at':'test'}
        fetcher=FakeFetcher()
        records,_=pipeline.discover(fetcher)
        self.assertEqual([r['id'] for r in records],['10.1/ok'])
        self.assertIn('until-pub-date',fetcher.url)
    def test_immutable_database_and_clean_restore(self):
        db=sqlite3.connect(':memory:');pipeline.initialize(db)
        self.assertGreater(db.execute('SELECT count(*) FROM observations').fetchone()[0],0)
        self.assertGreater(db.execute('SELECT count(*) FROM predictions').fetchone()[0],0)
        with self.assertRaises(sqlite3.IntegrityError):db.execute('UPDATE observations SET value=1')
        with self.assertRaises(sqlite3.IntegrityError):db.execute('UPDATE predictions SET value=1')
    def test_editorial_hash_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);data=root/'data';data.mkdir()
            draft={'id':'monthly-2026-11','period':'2026-11','snapshot_id':'sample','title':'Draft','sections':[{'title':str(i),'text':'Reviewed facts with limitations'} for i in range(13)]}
            draft['content_hash']=pipeline.digest({k:draft[k] for k in ('period','sections','snapshot_id')})
            path=root/'draft.json';path.write_text(json.dumps(draft))
            with patch.object(reports,'ROOT',root),patch.object(reports,'DATA',data):
                with self.assertRaises(ValueError):reports.approve(path,'Editor','Checked sources and limitations','wrong')
                approved=reports.approve(path,'Editor','Checked sources and limitations',draft['content_hash'])
                self.assertEqual(approved['status'],'approved')
                with self.assertRaises(ValueError):reports.approve(path,'Editor','Checked sources and limitations',draft['content_hash'])
                self.assertTrue((root/'reports'/(approved['id']+'.html')).exists())

if __name__=='__main__':unittest.main()
