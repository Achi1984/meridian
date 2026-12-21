import unittest
from datetime import datetime, timezone
from observe import pin, schedule
from sources import attention, transfers, cliffs, ASSETS, TOPIC, WALLET
from study import DAY, H, compare, evaluate, select, sectors, midnight


class Study(unittest.TestCase):
    def setUp(self):
        self.day = 20*DAY
        self.p = {t:100 for t in range(10*DAY,30*DAY,DAY)}
        self.f = {t:.001 for t in range(10*DAY,30*DAY,8*H)}

    def test_sign_and_fees(self):
        r = compare(self.p,self.f,self.day)['before']
        self.assertAlmostEqual(r['long'],-2.26)
        self.assertAlmostEqual(r['short'],1.94)
        self.assertAlmostEqual(r['short_stress'],1.78)
        self.p[self.day+8*DAY] = 110
        q = compare(self.p,self.f,self.day)['after']
        self.assertAlmostEqual(q['long'],10-2.1-.168)
        self.assertAlmostEqual(q['long']+q['short'],-.336)

    def test_missing(self):
        del self.f[self.day-8*H]
        with self.assertRaises(ValueError):
            compare(self.p,self.f,self.day)

    def test_no_partial_pairs(self):
        self.p.pop(self.day+2*DAY)
        a,b = evaluate({'cliff':{'sui':[self.day]}},
                       {'SUI':dict(price=self.p,rates=self.f)},30*DAY)
        self.assertEqual((len(a),len(b)),(0,1))

    def test_spacing(self):
        self.assertEqual(select([0,DAY,15*DAY,16*DAY,0]),[0,15*DAY])

    def test_calendar(self):
        day = midnight('2027-01-01')
        state = {}
        event = dict(token='sui',day='2027-01-01',amount=5)
        pin(state,[event],day-7*DAY)
        self.assertFalse(state)
        pin(state,[event],day-8*DAY)
        pin(state,[dict(event,amount=9)],day-8*DAY+5)
        pin(state,[],day)
        self.assertEqual(state['sui:2027-01-01']['amount'],5)

    def test_grouping(self):
        event = dict(timestamp=100,kind='scheduled',unlockType='cliff',noOfTokens=[10])
        self.assertEqual(cliffs([event,event,dict(event,unlockType='linear')]),[(100,20)])

    def test_lagged_sector(self):
        book = {t:dict(price=self.p.copy()) for t in ['BTC','SOL','AVAX','SUI']}
        book['BTC']['price'][self.day] = 200
        book['BTC']['price'][self.day-DAY] = 105
        self.assertAlmostEqual(sectors(book,self.day)[0]['vs_btc_7d'],-5)


class Monitoring(unittest.TestCase):
    def test_stream(self):
        now = 100000
        def post(i):
            return dict(id=i,user=dict(id=i),body='text '+str(i),
                        created_at=datetime.fromtimestamp(now-3,timezone.utc).isoformat())
        messages = [post(i) for i in range(5)]
        messages += [post(0),dict(post(6),body='text 1'),dict(post(7),reshare_message=True)]
        self.assertIsNone(attention(messages,now,[])['spike'])
        history = [dict(authors=1,time=now-i*3600,censored=False) for i in range(1,7)]
        r = attention(messages,now,history)
        self.assertEqual(r['authors'],5)
        self.assertTrue(r['spike'])
        self.assertTrue(attention([post(i) for i in range(30)],now,[])['censored'])

    def test_chain(self):
        topics = [TOPIC,'0x'+'0'*64,'0x'+'0'*24+WALLET]
        log = dict(transactionHash='hash',logIndex='0x1',blockNumber='0xc',
                   address=next(iter(ASSETS)),topics=topics,data=hex(100000*10**6))
        rows = transfers([log,log],10,14)
        self.assertEqual(len(rows),1)
        self.assertTrue(rows['hash:0x1']['large'])
        self.assertEqual(rows['hash:0x1']['direction'],'in')
        with self.assertRaises(ValueError):
            transfers([dict(log,removed=True)],10,14)

    def test_calendar_without_page(self):
        items = [dict(gecko_id='sui',upcomingEvent=[dict(kind='scheduled',unlockType='cliff',
                                                        noOfTokens=[50],timestamp=200)])]
        row, = schedule([],items,100)
        self.assertIsNone(row["slug"])
        self.assertEqual(row["amount"],50)

    def test_censoring_and_overlap(self):
        stamp = datetime.fromtimestamp(99990,timezone.utc).isoformat()
        posts = [dict(id=i,user={'id':i},created_at=stamp,body=str(i)) for i in range(30)]
        history = [dict(authors=1,time=100000-i*3600,censored=i>6) for i in range(1,11)]
        self.assertIsNone(attention(posts[:8],100000,history)['spike'])
        self.assertIsNone(attention(posts,100000,history[:6])['spike'])
        self.assertIsNone(attention(posts[:8],100000,history[:3]*2)['baseline'])

    def test_control(self):
        from study import controls
        p = {t:100 for t in range(10*DAY,30*DAY,DAY)}
        f = {t:0 for t in range(10*DAY,30*DAY,8*H)}
        row = dict(sample='cliff',token='sui',day=20*DAY,**compare(p,f,20*DAY))
        self.assertEqual(controls([row],{})['cliff'],{})
        ctrl = controls([row],{'BTC':dict(price=p,rates=f)})
        self.assertEqual(ctrl['cliff']['before']['excess_mean'],0)

    def test_stale_chain(self):
        from unittest.mock import patch
        from sources import chain
        tip = dict(result=dict(number=hex(200),timestamp=hex(50)))
        with patch('sources.read',return_value=tip) as get, patch('sources.time.time',return_value=5000):
            with self.assertRaises(ValueError):
                chain(199)
            self.assertEqual(get.call_count,2)
            with self.assertRaises(ValueError):
                chain(200)

    def test_funding_pages(self):
        from unittest.mock import patch
        from study import rates
        today = 100*DAY
        def page(sym,url):
            end = int(url.split('&after=')[1])//1000 if '&after=' in url else today+H
            return [dict(fundingTime=str(t*1000),realizedRate='0.001',instId='SUI-USDT-SWAP')
                    for t in range(end-H,end-401*H,-H)]
        with patch('study.okx',side_effect=page) as get:
            self.assertIn(today-67*DAY,rates('SUI',today))
            self.assertEqual(get.call_count,5)

    def test_recent_listing(self):
        from unittest.mock import patch
        from study import rates
        page = dict(code='0',data=[dict(fundingTime='8640000000',realizedRate='0.001',
                                       instId='SUI-USDT-SWAP')])
        with patch('study.read',side_effect=[page,dict(code='0',data=[])]) as get:
            self.assertEqual(rates('SUI',101*DAY),{100*DAY:.001})
            self.assertEqual(get.call_count,2)
        with patch('study.read',return_value=dict(code='0',data=[])):
            with self.assertRaises(ValueError):
                rates('SUI',101*DAY)
