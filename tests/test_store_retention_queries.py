"""Direct tests for the retention and stale-revival read queries on DashboardStore."""
import unittest

from hypothesis import example, given, settings
from hypothesis import strategies as st

from nornir_dashboard.store import CLEAR, DashboardStore

_DAY = 86400.0
_NOW = 2_000_000_000.0


class StoreTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.store = DashboardStore(":memory:")
        self.addCleanup(self.store.close)


class TestListExpiredRunIds(StoreTestCase):
    """list_expired_run_ids drives the retention sweep in main.py."""

    def test_non_positive_window_returns_nothing(self) -> None:
        self.store.ensure_run("old", now=1.0)
        self.assertEqual(self.store.list_expired_run_ids(0, now=_NOW), [])
        self.assertEqual(self.store.list_expired_run_ids(-3, now=_NOW), [])

    def test_exact_cutoff_is_kept_and_older_is_expired(self) -> None:
        cutoff = _NOW - 2 * _DAY
        self.store.ensure_run("at_cutoff", now=cutoff)
        self.store.ensure_run("just_older", now=cutoff - 1.0)
        self.store.ensure_run("newer", now=cutoff + 1.0)
        self.assertEqual(self.store.list_expired_run_ids(2, now=_NOW), ["just_older"])

    def test_null_last_seen_falls_back_to_first_seen(self) -> None:
        self.store.ensure_run("R1", now=_NOW - 10 * _DAY)
        self.store.update_run_fields("R1", {"last_seen": CLEAR})
        self.assertEqual(self.store.list_expired_run_ids(5, now=_NOW), ["R1"])
        self.assertEqual(self.store.list_expired_run_ids(20, now=_NOW), [])

    def test_both_timestamps_null_treated_as_epoch_zero(self) -> None:
        self.store.ensure_run("R1", now=_NOW)
        self.store.update_run_fields("R1", {"last_seen": CLEAR, "first_seen": CLEAR})
        self.assertEqual(self.store.list_expired_run_ids(1, now=_NOW), ["R1"])

    def test_last_seen_wins_over_first_seen(self) -> None:
        self.store.ensure_run("R1", now=_NOW - 30 * _DAY)
        self.store.ensure_run("R1", now=_NOW)  # refreshes last_seen only
        self.assertEqual(self.store.list_expired_run_ids(1, now=_NOW + 0.5 * _DAY), [])

    @settings(max_examples=50, deadline=None)
    @example(days=1.0, age=86400.0)
    @given(days=st.floats(min_value=0.01, max_value=3650.0),
           age=st.floats(min_value=0.0, max_value=4000.0 * _DAY))
    def test_expired_iff_age_exceeds_window(self, days: float, age: float) -> None:
        store = DashboardStore(":memory:")
        try:
            last_seen = _NOW - age
            store.ensure_run("R1", now=last_seen)
            cutoff = _NOW - days * _DAY
            expected = ["R1"] if last_seen < cutoff else []
            self.assertEqual(store.list_expired_run_ids(days, now=_NOW), expected)
        finally:
            store.close()


class TestGetRunStatus(StoreTestCase):
    """get_run_status drives the stale-revival check in mqtt_subscriber."""

    def test_unknown_run_is_none(self) -> None:
        self.assertIsNone(self.store.get_run_status("ghost"))

    def test_new_run_reports_running(self) -> None:
        self.store.ensure_run("R1")
        self.assertEqual(self.store.get_run_status("R1"), "running")

    def test_stored_status_is_returned_as_str(self) -> None:
        self.store.ensure_run("R1")
        self.store.update_run_fields("R1", {"status": "stale"})
        status = self.store.get_run_status("R1")
        self.assertIsInstance(status, str)
        self.assertEqual(status, "stale")

    def test_null_status_is_none(self) -> None:
        self.store.ensure_run("R1")
        self.store.update_run_fields("R1", {"status": CLEAR})
        self.assertIsNone(self.store.get_run_status("R1"))


if __name__ == "__main__":
    unittest.main()
