from datetime import datetime
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from feed import JST, build_feed, merge_rows, validate_public

NOW = datetime(2026, 12, 10, 16, tzinfo=JST)

def approved(**updates):
    row = {"id": "muse-intake-20261212-1900-bs12", "seriesId": "muse-test-series",
           "title": "テスト用放送", "stationId": "bs12",
           "start": "2026-12-12T19:00:00+09:00", "end": "2026-12-12T20:00:00+09:00",
           "genreIds": ["movie"], "checkedAt": NOW.isoformat(), "updatedAt": NOW.isoformat(),
           "status": "provider_confirmed", "publicationApproved": True,
           "origin": "muse_confirmed_intake", "museDeliveryDate": "2026-12-10"}
    return dict(row, **updates)

def build(new, ordinary=()):
    return build_feed(list(ordinary), {"rows": []}, NOW, True, muse_confirmed=new)[0]

class TestMuseConfirmed(unittest.TestCase):
    def test_confirmed_without_url_only_from_trusted_input(self):
        with self.assertRaisesRegex(ValueError, "出典URL"):
            merge_rows([approved()], NOW)
        result = build([approved()])
        self.assertEqual(1, validate_public(result))
        for field in ("sourceUrl", "museDeliveryDate", "origin"):
            self.assertNotIn(field, result["programs"][0])

    def test_rejects_invalid_or_unconfirmed(self):
        for updates in (dict(status="provider_reported"), dict(publicationApproved=False),
                        dict(origin="other"), dict(sourceUrl="http://invalid.invalid/"),
                        dict(stationId="unknown"), dict(genreIds=["unknown"]),
                        dict(end="2026-12-12T18:55:00+09:00"),
                        dict(start="2026-12-12T10:00:00Z"),
                        dict(museDeliveryDate="2026-12-01")):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                build([approved(**updates)])

    def test_conflict_keeps_ordinary_slot(self):
        ordinary = approved(id="current", title="別の番組", origin="official", sourceUrl="https://example.org/")
        self.assertEqual(["current"], [x["id"] for x in build([approved()], [ordinary])["programs"]])

    def test_overlapping_muse_slots_are_both_held(self):
        second = approved(start="2026-12-12T19:30:00+09:00", end="2026-12-12T20:30:00+09:00",
                          title="別の番組", id="muse-intake-20261212-1930-bs12")
        self.assertEqual([], build([approved(), second])["programs"])
        self.assertEqual([], build([approved(), approved()])["programs"])

    def test_expired_row_does_not_publish(self):
        row = approved(museDeliveryDate="2026-12-07", id="muse-intake-20261210-1500-bs12",
                       start="2026-12-10T15:00:00+09:00", end="2026-12-10T15:25:00+09:00")
        self.assertEqual([], build([row])["programs"])
