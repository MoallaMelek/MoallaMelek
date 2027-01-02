import datetime as dt
import importlib.util
import unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('cards',Path(__file__).parents[1]/'scripts/generate_cards.py')
cards=importlib.util.module_from_spec(spec);spec.loader.exec_module(cards)

class StreakBoundaryTests(unittest.TestCase):
    def test_year_boundary_and_unfinished_today(self):
        days=[{'date':d,'contributionCount':1} for d in ['2025-12-30','2025-12-31','2026-01-01']]
        self.assertEqual(cards.streak_metrics(days,dt.date(2026,1,2)),{'current':3,'longest':3,'active_days':3})
        self.assertEqual(cards.streak_metrics(days,dt.date(2026,1,3))['current'],0)

    def test_inactive_gap_breaks_longest_streak_and_future_is_ignored(self):
        days=[{'date':d,'contributionCount':1} for d in ['2026-01-01','2026-01-03','2026-01-04','2026-01-06']]
        self.assertEqual(cards.streak_metrics(days,dt.date(2026,1,4)),{'current':2,'longest':2,'active_days':3})

    def test_calendar_duplicates_do_not_inflate_activity(self):
        days=[{'date':'2026-01-01','contributionCount':2}]*3
        self.assertEqual(len(cards.calendar_days(days,dt.date(2026,1,1))),1)
        self.assertEqual(cards.streak_metrics(days,dt.date(2026,1,1))['active_days'],1)

    def test_consistency_allows_only_one_gap_across_new_year(self):
        today = dt.date(2027, 1, 2)
        days = [{"date": (today - dt.timedelta(days=i)).isoformat(), "contributionCount": 1}
                for i in range(15) if i not in (3, 13)]
        self.assertEqual(cards.consistency_span(days, today), 13)
        self.assertEqual(cards.streak_metrics(days, today)["current"], 3)
        self.assertIn(">13 days</text>", cards.consistency_card(days, today))

    def test_consistency_does_not_add_unfinished_or_trailing_days(self):
        today = dt.date(2027, 1, 2)
        days = [{"date": "2027-01-01", "contributionCount": 2},
                {"date": "2027-01-02", "contributionCount": 0},
                {"date": "2027-01-03", "contributionCount": 9}]
        self.assertEqual(cards.consistency_span(days, today), 1)
        self.assertEqual(cards.consistency_span([], today), 0)
        self.assertEqual(cards.consistency_span(days, dt.date(2027, 1, 6)), 0)
