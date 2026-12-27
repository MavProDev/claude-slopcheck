import unittest
from datetime import date

from tallybill.config import parse_config
from tallybill.durations import parse_duration, round_up
from tallybill.entries import in_period
from tallybill.errors import BillError

from .helpers import entries_from, make_config


class Durations(unittest.TestCase):
    def test_accepted_forms(self):
        forms = {"1:30": 90, "1.5": 90, "1h30m": 90, "2h": 120, "45m": 45, " 0:05 ": 5, "1.33": 80}
        for text, minutes in forms.items():
            with self.subTest(text):
                self.assertEqual(parse_duration(text), minutes)

    def test_refused_forms(self):
        for text in ("", "0", "0:00", "1:75", "-1", "1,5", "soon"):
            with self.subTest(text), self.assertRaises(BillError):
                parse_duration(text)

    def test_round_up(self):
        self.assertEqual([round_up(n, 15) for n in (1, 15, 16, 100)], [15, 15, 30, 105])


class Entries(unittest.TestCase):
    def setUp(self):
        self.config = make_config(name="Acme Ltd", aliases=["Acme Corp"])

    def test_clients_by_id_name_and_alias(self):
        rows = [f"2026-03-02,{name},Web,Ana,1h," for name in ("acme", "ACME ltd", " Acme  Corp ")]
        self.assertEqual({entry.client for entry in entries_from(rows, self.config)}, {"acme"})

    def test_unknown_client_is_reported(self):
        rows = ["2026-03-02,acme,Web,Ana,1h,", "2026-03-02,Nobody,Web,Ana,1h,"]
        try:
            entries_from(rows, self.config)
        except BillError as error:
            self.assertIn("line 3", str(error))
            self.assertIn("Nobody", str(error))

    def test_bad_duration_names_the_line(self):
        with self.assertRaisesRegex(BillError, "line 2: not a duration"):
            entries_from(["2026-03-02,acme,Web,Ana,soon,"], self.config)

    def test_period_includes_both_ends(self):
        rows = [f"2026-03-0{n},acme,Web,Ana,1h," for n in range(1, 6)]
        chosen = in_period(entries_from(rows, self.config), date(2026, 3, 2), date(2026, 3, 4))
        self.assertEqual([entry.day.day for entry in chosen], [2, 3, 4])

    def test_equal_rows_have_different_fingerprints(self):
        found = entries_from(["2026-03-02,acme,Web,Ana,1h,Call"] * 2, self.config)
        self.assertNotEqual(found[0].fingerprint, found[1].fingerprint)


class Config(unittest.TestCase):
    def test_refused_settings(self):
        bad = [
            {"increment": 10}, {"tax": -1}, {"tax": 101}, {"terms": "14"}, {"discount": "ten"},
            {"rates": []}, {"rates": [{"hourly": 92.5}]}, {"colour": "red"},
            {"rates": [{"hourly": 90}, {"hourly": 95}]},
        ]
        for client in bad:
            with self.subTest(client), self.assertRaises(BillError):
                make_config(**client)

    def test_shared_alias_is_refused(self):
        rates = [{"hourly": 90}]
        clients = {"a": {"aliases": ["Shop"], "rates": rates}, "b": {"name": "shop", "rates": rates}}
        with self.assertRaisesRegex(BillError, "names both a and b"):
            parse_config({"business": {"name": "Me"}, "clients": clients})
