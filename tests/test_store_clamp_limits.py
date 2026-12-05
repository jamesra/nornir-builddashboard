"""Pin the page-size clamps: events keep the value as given, runs coerce with a default."""

from __future__ import annotations

import unittest

from hypothesis import example, given
from hypothesis import strategies as st

from nornir_dashboard.store import (
    EVENTS_LIMIT_MAX,
    RUNS_LIMIT_DEFAULT,
    RUNS_LIMIT_MAX,
    clamp_events_limit,
    clamp_runs_limit,
)


def _reference_clamp(limit: int, maximum: int) -> int:
    return min(max(limit, 1), maximum)


class ClampLimitsTest(unittest.TestCase):
    @given(st.integers(min_value=-(10**12), max_value=10**12))
    @example(0)
    @example(1)
    @example(EVENTS_LIMIT_MAX)
    @example(EVENTS_LIMIT_MAX + 1)
    @example(RUNS_LIMIT_MAX + 1)
    def test_integers_clamp_to_range(self, limit: int) -> None:
        self.assertEqual(clamp_events_limit(limit), _reference_clamp(limit, EVENTS_LIMIT_MAX))
        self.assertEqual(clamp_runs_limit(limit), _reference_clamp(limit, RUNS_LIMIT_MAX))

    def test_runs_limit_coerces_text_and_defaults_on_garbage(self) -> None:
        self.assertEqual(clamp_runs_limit("7"), 7)  # type: ignore[arg-type]
        self.assertEqual(clamp_runs_limit("-3"), 1)  # type: ignore[arg-type]
        self.assertEqual(clamp_runs_limit(None), RUNS_LIMIT_DEFAULT)  # type: ignore[arg-type]
        self.assertEqual(clamp_runs_limit("x"), RUNS_LIMIT_DEFAULT)  # type: ignore[arg-type]
        self.assertEqual(clamp_runs_limit(5.9), 5)  # type: ignore[arg-type]

    def test_events_limit_does_not_coerce(self) -> None:
        self.assertEqual(clamp_events_limit(7.5), 7.5)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
