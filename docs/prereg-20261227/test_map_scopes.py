import csv,unittest
from collections import Counter
import map_scopes as m

class Mapping(unittest.TestCase):
    def setUp(self):
        with open(m.HERE/'map.csv') as f:self.rows=list(csv.DictReader(f))
        self.by={r['scope']:r for r in self.rows}
    def test_population(self):
        self.assertEqual(len(self.rows),len(self.by))
        self.assertEqual(Counter(r['resolution'] for r in self.rows),dict(work_package=1605,pr_only=35,range_only=2,reference_only=1))
        self.assertEqual(sum(r['previous']=='ambiguous' and bool(r['lead_issue']) for r in self.rows),343)
        self.assertTrue(all(r['use']=='document_only' for r in self.rows))
    def test_roles(self):
        for k,n in [('M19.183','2751'),('RE134','2884'),('MA04','2527'),('M23.51','3015'),('RE35','2777'),('RE36','2778')]:
            self.assertEqual(self.by[k]['lead_issue'],n)
        self.assertEqual(self.by['M19.183']['task_issues'],'2752')
        self.assertEqual(self.by['LS15']['task_issues'],'2165')
        self.assertEqual(self.by['LS15']['lead_issue'],'')
        self.assertEqual(self.by['M-LS15']['pr_refs'],'2167')
    def test_reject_wrong_issue(self):
        with self.assertRaises(ValueError):
            list(m.resolve([dict(scope='M19.183',issue_refs='2752',pr_refs='2756')],{}))
    def test_body_hashes(self):
        with open(m.HERE/'map_sources.csv') as f:src=list(csv.DictReader(f))
        self.assertEqual([int(r['number']) for r in src],list(range(2160,3030)))
        self.assertTrue(all(len(r['body_sha256'])==64 for r in src))
