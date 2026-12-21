import unittest
from unittest.mock import patch
from engine import advance, signals, midnight, DAY
from launch import market, funding, display

D = midnight('2027-01-01')


def seed(bot):
    return dict(bot=bot,paper=True,initial=1000,positions={},closed=[],used=[],calendar={},
                start=0,last=0,equity=1000,peak=1000,max_dd=0,halt=False)


def snapshot(t, phase='bear', spike=True):
    return dict(source='123',errors={},
                calendar=dict(observed=t,events=[dict(token='sui',day='2027-01-01')]*2),
                sector=dict(asof=t-DAY,context=dict(phase=phase,fetched=t*1000),
                    groups=[dict(name='AI',members=['TAO'],median_7d=1,vs_btc_7d=2)]),
                attention=dict(TAO=dict(time=t,spike=spike,censored=False,authors=12,reference_windows=6)))


def tick(s,t,data,price=100,rate=0,volume=2000000):
    return advance(s,s['bot'],data,t,lambda sym,p:dict(time=t,cadence=3600,next=t+3600,ask=price,
                   bid=price,rates=rate,volume=volume))


class Paper(unittest.TestCase):
    def test_isolation(self):
        for bot in ['MR07','MR08','MR09','MR10']:
            s=tick(seed(bot),D,{})
            self.assertEqual(s['equity'],1000)
            self.assertIn(bot,display(s))
        with self.assertRaises(ValueError):
            advance(seed('MR07'),'MR08',{},D,None)

    def test_before(self):
        t=D-7*DAY
        self.assertFalse(tick(seed('MR07'),t,snapshot(t))['positions'])
        s=tick(seed('MR07'),t-3600,snapshot(t-3600))
        s=tick(s,t,snapshot(t))
        self.assertEqual(len(s['positions']),1)
        self.assertAlmostEqual(s['equity'],999.84)
        s=tick(s,D,{},90,.002)
        self.assertEqual(len(s['closed']),1)
        self.assertAlmostEqual(s['equity'],1010.048)

    def test_after(self):
        for bot,phase,count in [('MR08','bull',1),('MR09','bear',1),('MR09','bull',0)]:
            s=tick(seed(bot),D-3500,snapshot(D-3500))
            s=tick(s,D+DAY,snapshot(D+DAY,phase))
            self.assertEqual(len(s['positions']),count)
            if count:
                self.assertEqual(s['positions']['SUI']['due'],D+8*DAY)

    def test_no_late_backfill(self):
        for bot in ('MR08','MR09'):
            self.assertFalse(tick(seed(bot),D+DAY,snapshot(D+DAY))['positions'])
            s=tick(seed(bot),D-600,snapshot(D-600))
            self.assertFalse(tick(s,D+2*DAY,snapshot(D+2*DAY))['positions'])

    def test_withdrawn(self):
        s=tick(seed('MR08'),D-3600,snapshot(D-3600))
        data=snapshot(D-300)
        data['calendar']['events']=[]
        s=tick(s,D-300,data)
        self.assertFalse(tick(s,D+DAY,snapshot(D+DAY))['positions'])

    def test_social(self):
        for a in (False,None):
            self.assertFalse(tick(seed('MR10'),D,snapshot(D,spike=a))['positions'])
        self.assertFalse(tick(seed('MR10'),D,snapshot(D),volume=100)['positions'])
        s=tick(seed('MR10'),D,snapshot(D))
        self.assertEqual(s['positions']['TAO']['side'],1)
        s=tick(s,D+7*DAY,{},110,.001)
        self.assertAlmostEqual(s['equity'],1009.732)

    def test_freshness(self):
        self.assertFalse(tick(seed('MR10'),D,snapshot(D-6000))['positions'])
        s=tick(seed('MR09'),D-300,snapshot(D-300))
        data=snapshot(D+DAY)
        data['sector']['context']=None
        self.assertFalse(tick(s,D+DAY,data)['positions'])

    def test_drawdown(self):
        s=tick(seed('MR08'),D-300,snapshot(D-300))
        s=tick(s,D+DAY,snapshot(D+DAY))
        s=tick(s,D+2*DAY,{},260)
        self.assertTrue(s['halt'])
        self.assertFalse(tick(s,D+8*DAY,{},250)['positions'])

    def test_funding_gaps(self):
        r=[dict(fundingTime=t*1000,realizedRate='.001') for t in (3600,7200,10800)]
        self.assertAlmostEqual(funding(r,3600,10800,3600),.003)
        with self.assertRaises(ValueError):
            funding(r[1:],3600,10800,3600)

    def test_ticker(self):
        current=dict(ts=D*1000,nextFundingTime=(D+7200)*1000,fundingTime=(D+3600)*1000)
        q=dict(ts=D*1000,bidPx='100',askPx='100.1',volCcy24h='20000')
        with patch('launch.api',side_effect=[[current],[q]]),patch('launch.time.time',return_value=D):
            self.assertEqual(market('SUI',None)['volume'],2000000)
        with patch('launch.api',side_effect=[[current],[q]]),patch('launch.time.time',return_value=D+120):
            with self.assertRaises(ValueError):
                market('SUI',None)

    def test_midnight_revision(self):
        for bot in ('MR08','MR09'):
            s=tick(seed(bot),D-3500,snapshot(D-3500))
            data=snapshot(D-780)
            data['calendar']['events']=[]
            s=tick(s,D+720,data)
            self.assertFalse(tick(s,D+DAY,snapshot(D+DAY))['positions'])

    def test_missing_middle(self):
        r=[dict(fundingTime=t*1000,realizedRate='.001') for t in (3600,10800)]
        with self.assertRaises(ValueError):
            funding(r,3600,10800,3600)

    def test_six_hours(self):
        current=dict(ts=D*1000,fundingTime=(D+21600)*1000,nextFundingTime=(D+43200)*1000)
        q=dict(ts=D*1000,bidPx='100',askPx='100.1',volCcy24h='20000')
        r=[dict(fundingTime=t*1000,realizedRate='.001') for t in (D-21600,D)]
        with patch('launch.api',side_effect=[[current],[q],r]),patch('launch.time.time',return_value=D):
            result=market('SUI',dict(updated=D-25000,next=D-21600,cadence=21600))
            self.assertAlmostEqual(result['rates'],.002)
            self.assertEqual(result['cadence'],21600)

    def test_shorter_interval(self):
        now=D+12*3600+720
        current=dict(ts=now*1000,fundingTime=(D+16*3600)*1000,nextFundingTime=(D+20*3600)*1000)
        q=dict(ts=now*1000,bidPx='100',askPx='100.1',volCcy24h='20000')
        rows=[dict(fundingTime=(D+h*3600)*1000,realizedRate='.001') for h in (8,12,14)]
        p=dict(updated=D+3600,next=D+8*3600,cadence=28800)
        with patch('launch.api',side_effect=[[current],[q],rows]),patch('launch.time.time',return_value=now):
            self.assertAlmostEqual(market('SUI',p)['rates'],.002)
        for missing in ([],rows[1:],rows+[dict(fundingTime=(D+9*3600)*1000,realizedRate='.001')]):
            with patch('launch.api',side_effect=[[current],[q],missing]),patch('launch.time.time',return_value=now):
                with self.assertRaises(ValueError):
                    market('SUI',p)

    def test_upcoming_change_is_not_retroactive(self):
        now=D+8*3600+720
        current=dict(ts=now*1000,fundingTime=(D+16*3600)*1000,nextFundingTime=(D+20*3600)*1000)
        q=dict(ts=now*1000,bidPx='100',askPx='100.1',volCcy24h='20000')
        rows=[dict(fundingTime=(D+8*3600)*1000,realizedRate='.001')]
        p=dict(updated=D+3600,next=D+8*3600,cadence=28800)
        with patch('launch.api',side_effect=[[current],[q],rows]),patch('launch.time.time',return_value=now):
            result=market('SUI',p)
            self.assertAlmostEqual(result['rates'],.001)
            self.assertEqual(result['next'],D+16*3600)
            self.assertEqual(result['cadence'],14400)
