import json
import sqlite3
import unittest
from check import ROOT,check,load


class Check(unittest.TestCase):
    def setUp(self):
        self.data = load()

    def test_published(self):
        self.assertEqual(check(self.data),json.loads((ROOT/'result.json').read_text()))

    def test_second_symbol_same_time(self):
        row = dict(self.data['groups'][0],symbol='ALGO')
        self.data['groups'].append(row)
        with self.assertRaisesRegex(ValueError,'duplicate'):
            check(self.data)

    def test_xrp_2026(self):
        d = self.data
        removed = [r for r in d['qt680'] if r['symbol']=='XRP' and r['side']=='-1']
        self.assertEqual(len(removed),22)
        d['qt680'] = [r for r in d['qt680'] if r not in removed]
        with self.assertRaisesRegex(ValueError,'reference calendar'):
            check(d)

    def test_history_at_exit(self):
        r = self.data['curve'][2]
        self.assertEqual(r['start'],self.data['curve'][1]['end'])
        r['history']='2'
        with self.assertRaisesRegex(ValueError,'curve'):
            check(self.data)

    def test_duplicate(self):
        self.data['net'][1]=self.data['net'][0]
        with self.assertRaisesRegex(ValueError,'path key'):
            check(self.data)

    def test_missing_zero_fill(self):
        d = self.data
        d['stress'].remove(next(r for r in d['stress'] if float(r['filled'])==0))
        with self.assertRaisesRegex(ValueError,'missing event'):
            check(d)

    def test_disagree(self):
        self.data['stress'][0]['filled']='0'
        with self.assertRaisesRegex(ValueError,'cannot pool'):
            check(self.data)

    def test_overfill(self):
        self.data['stress'][0]['filled']='99999'
        with self.assertRaisesRegex(ValueError,'overfill'):
            check(self.data)

    def test_independent_sql(self):
        db = sqlite3.connect(':memory:')
        db.execute('create table orders(t,s,qty real)')
        db.execute('create table model(t,s,c,m,d,goal real,qty real)')
        for k in ('qt680','qt700'):
            db.executemany('insert into orders values (?,?,?)',
                [(r['start'],r['symbol'],r['entry']) for r in self.data[k]
                 if (r['symbol'],r.get('side','-1')) in [('ALGO','1'),('XRP','-1')]
                 and r['start'][5:7]!='12'])
        for k in ('net','stress'):
            db.executemany('insert into model values (?,?,?,?,?,?,?)',
                [(r['start'],r['symbol'],k,r['mode'],r['delay'],r['target'],r['filled'])
                 for r in self.data[k]])
        db.execute("""create view eligible as select a.t,a.s from orders a
          where a.qty>0 and (select count(*) from orders b where b.qty>0
          and datetime(b.t,'+120 minutes')<a.t)>=30""")
        db.execute("""create view matched as select * from model join eligible using(t,s)""")
        self.assertEqual(db.execute('select count(*) from matched').fetchone()[0],1494)
        counts = db.execute("""select t<'2026',d,c,m,count(*),sum(qty=0),
            sum(qty>0 and qty<goal),sum(qty=goal) from matched
            group by t<'2026',d,c,m""").fetchall()
        self.assertEqual(len(counts),36)
        out = check(self.data)
        for historical,delay,_,_,n,miss,partial,full in counts:
            cohort = out['history' if historical else 'selection']
            self.assertEqual(n,cohort['eligible'])
            self.assertEqual([miss,partial,full],[cohort[delay].get(k,0) for k in ('miss','partial','full')])
        db.close()
