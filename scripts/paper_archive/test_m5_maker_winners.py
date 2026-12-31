import copy
import unittest

import m5_maker_winners as m


def dossier(id_=m.MAKER):
    zips = list(range(1, 31))
    return dict(
        id=id_,
        zips=dict(listed=zips, stored=zips, expired=[], rejected=[]),
        index=[dict(asOf=t, sha256=str(t)) for t in (1, 2, 3)],
        exitNets=[-10.0, -5.5, 3.0] + [0.0] * 27, account=dict(realized=-12.5, net=-20.0, closed=30, open=2),
        costs=dict(feesUSDT=4.0, fundingPaidUSDT=1.0, stressNetUSDT=-25.0),
        negatives=dict(realizedNegative=True, netNegative=True), openNotSold=True,
        sample=dict(seed='s', checked=m.sample_ids(zips, 's'), matched=m.sample_ids(zips, 's')),
        readback=dict(verified=True, manifest='a' * 64, remoteManifest='a' * 64),
        lock=dict(writer=m.PROFILES[id_]['writer'], held=True, restartBlocked=True),
        separate={k: True for k in m.PROFILES[id_]['shared']})


class Gate(unittest.TestCase):
    def blockers(self, mutate, id_=m.MAKER):
        d = dossier(id_)
        mutate(d)
        return m.assess(d)['blockers']

    def test_complete_dossier_passes_for_each_id(self):
        for id_ in (m.MAKER, m.WINNERS):
            self.assertEqual(m.assess(dossier(id_))['blockers'], [])

    def test_non_losses_and_short_histories_block_even_when_consistent(self):
        for id_ in (m.MAKER, m.WINNERS):
            for value in (0.0, 1.0):
                for key in ('net', 'realized'):
                    d = dossier(id_)
                    d['account'][key] = value
                    d['negatives'][key+'Negative'] = False
                    if key == 'realized':
                        d['exitNets'] = [value] + [0.0] * 29
                    self.assertFalse(m.assess(d)['stopPrepared'])
            d = dossier(id_)
            d['exitNets'].pop()
            d['account']['closed'] = 29
            self.assertFalse(m.assess(d)['stopPrepared'])

    def test_ids_are_independent(self):
        d = dossier(m.WINNERS)
        d['lock']['writer'] = 'maker108.yml'
        self.assertIn('Sperre: falscher Schreiber', m.assess(d)['blockers'])
        self.assertEqual(m.assess(dossier(m.MAKER))['blockers'], [])

    def test_zip_gaps_block(self):
        def gap(d): d['zips']['stored'] = d['zips']['stored'][:-2]
        def expired(d): d['zips'].update(stored=d['zips']['stored'][:-1], expired=[30])
        def rejected(d): d['zips'].update(stored=d['zips']['stored'][:-1], rejected=[30])
        for mutate in (gap, expired, rejected):
            self.assertTrue(any(b.startswith('ZIP') for b in self.blockers(mutate)))

    def test_history_costs_results(self):
        self.assertTrue(self.blockers(lambda d: d['exitNets'].append(1.0)))
        self.assertIn('Kosten: feesUSDT fehlt', self.blockers(lambda d: d['costs'].update(feesUSDT=None)))
        self.assertTrue(self.blockers(lambda d: d['negatives'].update(netNegative=False)))
        self.assertTrue(self.blockers(lambda d: d.update(openNotSold=False)))
        with self.assertRaises(ValueError):
            self.blockers(lambda d: d['account'].update(net=float('nan')))

    def test_sample_readback_lock(self):
        self.assertTrue(self.blockers(lambda d: d['sample']['matched'].pop()))
        self.assertTrue(self.blockers(lambda d: d['sample'].update(checked=[1])))
        self.assertTrue(self.blockers(lambda d: d['readback'].update(remoteManifest='b' * 64)))
        self.assertTrue(self.blockers(lambda d: d['lock'].update(restartBlocked=False)))

    def test_missing_separate_collector_blocks(self):
        for id_ in (m.MAKER, m.WINNERS):
            for key in m.PROFILES[id_]['shared']:
                got = self.blockers(lambda d: d['separate'].update({key: False}), id_)
                self.assertEqual(got, [f'Getrennt: {key} nicht separat gesichert'])

    def test_sample_is_deterministic(self):
        self.assertEqual(m.sample_ids(range(1, 100), 'x'), m.sample_ids(range(1, 100), 'x'))
        self.assertEqual(len(m.sample_ids(range(1, 5), 'x')), 4)


if __name__ == '__main__':
    unittest.main()

