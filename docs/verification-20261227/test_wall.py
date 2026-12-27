import unittest
from wall import Scenario


def event(i, key="a", action="add", ticks=1, **snapshot):
    data = dict(scope="demo/Aurum/XAUUSD/USD/1oz", event=str(i), id=key,
                time="2026-01-02T10:01:00Z", action=action, ticks=ticks, stop=349000)
    if action=="add":
        base = dict(reconciled=True, asof=data["time"], quote_time=data["time"],
                    balance=10000000, equity=10000000, day_start=10000000,
                    peak=10000000, mark=350000, max_price=351000, other_caps=[],
                    outside_gross=0, gross_cap=5000000, group_cap=4500000,
                    outside_group_stress=0, friction=100)
        data["snapshot"] = base | snapshot
    return data


class Wall(unittest.TestCase):
    def setUp(self):
        self.s = Scenario()

    def check(self, e, verdict):
        state = self.s.step(e)
        self.assertEqual(state["verdict"],verdict)
        return state

    def test_flash_and_latch(self):
        self.check(event(1,equity=8500000),"loss")
        self.check(event(2,"b"),"halt")

    def test_stale_feed(self):
        self.check(event(1,quote_time="2026-01-02T10:00:00Z"),"stale")

    def test_repeat_after_cancel(self):
        self.check(event(1),"reserve")
        self.check(event(2,action="cancel_confirmed"),"cancel_confirmed")
        self.check(event(3),"duplicate")

    def test_missed_stop(self):
        self.check(event(1,action="stop_missed"),"stop_missed")
        self.check(event(2),"halt")

    def test_timeout_keeps_reservation(self):
        self.check(event(1),"reserve")
        self.assertEqual(self.check(event(2,action="timeout"),"timeout")["add"],1)
        self.check(event(3,"b"),"halt")
        self.check(event(4,action="fill"),"fill")

    def test_repeat_must_still_latch_loss(self):
        self.check(event(1),"reserve")
        self.check(event(2,equity=8500000),"loss")
        self.check(event(3,"next"),"halt")

    def test_timezone(self):
        self.check(event(1,asof="2026-01-02T11:01:00+01:00"),"invalid")

    def test_partial(self):
        self.check(event(1,ticks=10),"reserve")
        row=self.check(event(2,action="fill",ticks=4),"partial")
        self.assertEqual((row["held"],row["add"]),(4,6))
        self.check(event(3,"b",ticks=2),"aurum_limit")

    def test_gross_group_and_stop(self):
        self.check(event(1,outside_gross=4900000),"gross")
        self.check(event(2,"b",outside_group_stress=4200000),"group")
        self.check(event(3,"c",friction=50000),"stop_budget")

    def test_stricter_and_zero(self):
        self.check(event(1,other_caps=[0]),"aurum_limit")
        self.check(event(2,"b",balance=800000),"aurum_limit")
        self.check(event(3,"c",ticks=12),"aurum_limit")

    def test_kill_exit_and_overreservation(self):
        self.check(event(1),"reserve")
        self.check(event(2,action="fill"),"fill")
        self.check(event(3,action="kill"),"kill")
        self.check(event(4,"b"),"halt")
        self.check(event(5,"c","reduce") | dict(broker_reduce_only=False),"unsafe_reduction")
        self.check(event(6,"d","reduce") | dict(broker_reduce_only=True),"reduce_only")
        self.check(event(7,"e","reduce") | dict(broker_reduce_only=True),"unsafe_reduction")

    def test_bad_scope_clock_or_units(self):
        for e in [event(1)|dict(scope="other"),event(1,ticks=True),
                  event(1,mark=float("nan")), event(1)|dict(time="2027-01-01T00:00:00Z")]:
            self.assertEqual(Scenario().step(e)["verdict"],"invalid")

    def test_daily_boundary(self):
        self.check(event(1,equity=9700000),"loss")

    def test_repeated_fill_inconsistent(self):
        self.check(event(1),"reserve")
        self.check(event(2,action="fill"),"fill")
        self.check(event(2,action="fill"),"invalid")
        self.check(event(3,"b"),"invalid")

    def test_day_start_cannot_change(self):
        self.check(event(1),"reserve")
        self.check(event(2,"b",day_start=9600000,equity=9600000),"invalid")
        self.check(event(3,"c"),"invalid")

    def test_cross_day_rejected(self):
        self.check(event(1),"reserve")
        self.check(event(2,action="fill") | dict(time="2026-01-03T00:00:00Z"),"invalid")

    def test_previous_day_quote_denied(self):
        t="2026-01-02T00:00:15Z"
        self.check(event(1,asof=t,quote_time="2026-01-01T23:59:55Z") | dict(time=t),"stale")
