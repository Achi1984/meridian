import unittest

from short_radar import BAR, PANEL, observe_volume_filter


def panel(change, volume, confirmations=4):
    return {"BTC": {"changePct": change, "volumeMultiple": volume}, **{
        coin: {"buying": change > 0 and index < confirmations,
               "selling": change < 0 and index < confirmations}
        for index, coin in enumerate(PANEL[1:])}}


class VolumeFilterTest(unittest.TestCase):
    def test_only_btc_volume_blocks_and_near_misses_are_nested(self):
        state = {}
        for i, observation in enumerate((
            panel(1.5, 1.25), panel(-1.5, 1.2499), panel(-2, 1.4999),
            panel(2, 1.5), panel(1.4999, 1.4), panel(-2, 1.4, confirmations=3),
        )):
            observe_volume_filter(state, (i+1)*BAR, observation)
        study = state["volumeFilterStudy"]
        self.assertEqual(study["long"], {"eligible": 2, "blocked": 1, "nearMiss": 1})
        self.assertEqual(study["short"], {"eligible": 2, "blocked": 2, "nearMiss": 1})
        self.assertEqual(study["completeBars"], 6)
        self.assertEqual(study["incompleteBars"], 0)

    def test_registration_gaps_retries_and_older_closes(self):
        state = {"closedAt": BAR}
        full = panel(2, 1.25)
        partial = {k: v for k, v in full.items() if k != "LINK"}
        for end, row in ((3*BAR+1, full), (4*BAR, partial), (4*BAR, partial),
                         (4*BAR, full), (4*BAR, full), (6*BAR, partial),
                         (7*BAR, full), (6*BAR, full)):
            observe_volume_filter(state, end, row)
        study = state["volumeFilterStudy"]
        self.assertEqual(study["startClose"], 4*BAR)
        self.assertEqual(study["lastClose"], 7*BAR)
        self.assertEqual(study["lastComplete"], 7*BAR)
        self.assertEqual((study["completeBars"], study["incompleteBars"], study["missedBars"]), (2,1,1))
        self.assertEqual(study["long"]["nearMiss"], 2)

    def test_invalid_observations_remain_incomplete(self):
        state = {}
        for i, row in enumerate((panel(2, float("nan")), panel(2, -1), panel(0, None))):
            observe_volume_filter(state, (i+1)*BAR, row)
        self.assertEqual(state["volumeFilterStudy"]["incompleteBars"], 3)
        self.assertIsNone(state["volumeFilterStudy"]["lastComplete"])


if __name__ == "__main__":
    unittest.main()
