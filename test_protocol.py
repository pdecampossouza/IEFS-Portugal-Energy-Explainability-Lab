"""Lightweight tests for the teaching data contract and leakage boundaries."""
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
import run_experiment as lab
from prepare_region import aggregate

class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.d,cls.threshold,cls.vs,cls.ts=lab.load_examples(Path(__file__).parent/'data/Lisboa_CP1000_6h.csv')
    def test_counts(self):
        self.assertEqual(len(self.raw),1336)
        self.assertEqual(self.raw.energy_mwh.notna().sum(),1334)
        self.assertEqual(len(self.d),1328)
        self.assertEqual(self.d.phase.value_counts().to_dict(),{'bootstrap':661,'validation':334,'test':333})
    def test_lags(self):
        for dest,src,k in [(lab.LAGS[0],'energy_mwh',1),(lab.LAGS[1],'energy_mwh',4),*[(a,b,1) for a,b in zip(lab.CLIMATE[:4],self.raw.columns[1:])]]:
            np.testing.assert_array_equal(self.d[dest].values,self.raw[src].shift(k).loc[self.d.index].values)
    def test_threshold(self):
        expected=self.d.loc[self.d.phase=='bootstrap','energy_target_MWh'].quantile(.7)
        self.assertEqual(self.threshold,expected)
        self.assertAlmostEqual(expected,104.01)
        np.testing.assert_array_equal(self.d.target.values,(self.d.energy_target_MWh>=expected).astype(int).values)
    def test_scales_ignore_future(self):
        x,h,s,meta=lab.normalise(self.d,lab.CLIMATE+lab.LAGS)
        d=self.d.copy();d.loc[d.phase!='bootstrap','energy_target_MWh']=9999
        d.loc[d.phase!='bootstrap',lab.LAGS]=9999
        _,h2,s2,_=lab.normalise(d,lab.CLIMATE+lab.LAGS)
        np.testing.assert_array_equal(h,h2);np.testing.assert_array_equal(s.cutpoints,s2.cutpoints)
        self.assertTrue(np.all((x>=0)&(x<=1)))
    def test_aggregation_duplicates_and_gaps(self):
        start=datetime(2022,11,1,tzinfo=timezone.utc);hours=[start+timedelta(hours=i) for i in range(18)]
        e=[{'datahora':t.isoformat(),'consumo':1000} for i,t in enumerate(hours) if i!=13]
        e.append({'datahora':hours[7].isoformat(),'consumo':500})
        w={'utc_offset_seconds':0,'hourly':{'time':[t.replace(tzinfo=None).isoformat() for t in hours],'temperature_2m':[16]*18,'relative_humidity_2m':[75]*18,'shortwave_radiation':[100]*18}}
        rows,audit=aggregate(e,w)
        self.assertEqual(rows[0][1:],['6.00','12.0','0.0',75,100]);self.assertEqual(rows[1][1],'');self.assertEqual(rows[2][1],'');self.assertEqual(audit['valid_energy_blocks'],1)
    def test_calendar_baseline(self):
        x,*_=lab.normalise(self.d,lab.CLIMATE);y=self.d.target.to_numpy(int);rows,p=lab.baselines(x,y,self.d,661,995,self.threshold,'climate_calendar')
        r=next(r for r in rows if r['model']=='Calendar lookup' and r['phase']=='test')
        self.assertEqual((r['tn'],r['fp'],r['fn'],r['tp']),(213,6,0,114))

if __name__=='__main__':unittest.main(verbosity=2)
