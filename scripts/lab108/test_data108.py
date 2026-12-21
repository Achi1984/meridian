from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
import json

import data108 as d


class History(TestCase):
    def test_calendar_urls(self):
        self.assertEqual(len(d.DATES),26)
        self.assertEqual((d.END-d.TEST)//d.DAY,730)
        self.assertEqual(d.TEST-d.START,2*d.DAY)
        self.assertTrue(d.url('ETHUSDT',0,'1d').endswith('/ETHUSDT-1d-2024-11.zip'))
        self.assertTrue(d.url('ETHUSDT',24,'fundingRate').endswith('/ETHUSDT-fundingRate-2026-11.zip'))

    def test_prior_full_month(self):
        series=[[t,0,0,0,0,0,t+d.DAY-1,'3'] for t in range(d.DATES[0],d.TEST,d.DAY)]
        self.assertEqual(d.turnover(series,0),90)
        self.assertIsNone(d.turnover(series[1:],0))
        self.assertIsNone(d.turnover(series[:-1],0))
        self.assertIsNone(d.turnover(series+[series[-1]],0))
        self.assertEqual(d.rank({'B':{0:2,1:10},'A':{0:2},'C':{1:99}},1),['A','B'])
        self.assertEqual(d.rank({'B':{0:2,1:10},'A':{0:2},'C':{1:99}},2),['C','B'])

    def test_missing_data_not_zero_filled(self):
        def generate(url,files):
            if 'fundingRate' in url:
                return [[t,8,.01] for t in range(d.START,d.TEST,32*d.BAR)
                        if t!=d.START+32*d.BAR]
            return [[t,1,1,1,1,10,t+d.BAR-1,10] for t in range(d.START,d.TEST,d.BAR)
                    if t!=d.START+d.BAR]
        with patch.object(d,'rows',side_effect=generate), TemporaryDirectory() as work:
            folder=Path(work)
            _,meta,errors=d.market(folder,'ETH',{0})
            self.assertFalse(errors)
            self.assertEqual(meta['bars'],191)
            obj=json.loads((folder/'ETH.json').read_text())
            self.assertIsNone(obj['bars'][1])
            self.assertEqual(obj['bars'][2]['quote'],10.)
            self.assertEqual(obj['gaps'],[d.START+32*d.BAR])
            self.assertNotIn(str(d.START+32*d.BAR),obj['rates'])

    def test_directory_filters_contracts(self):
        node='<CommonPrefixes><Prefix>'+d.PREFIX+'{}USDT/</Prefix></CommonPrefixes>'
        payload=('<ListBucketResult xmlns="urn:bucket"><IsTruncated>false</IsTruncated>'
                 +''.join(node.format(i) for i in range(160))+node.format('BAD_')
                 +'</ListBucketResult>')
        with patch.object(d,'get',return_value=payload.encode()):
            self.assertEqual(len(d.directory()),160)

    def test_asset_exclusions(self):
        for c in ('SNDK','MU','NATGAS','DELL','TQQQ','AXTI','SAMSUNG','MINIMAX'):
            self.assertIn(c,d.SKIP)
        self.assertTrue(set(d.CORE).isdisjoint(d.SKIP))
