import json
import tempfile
import unittest
from pathlib import Path

from src.extract import records


class JsonlExtractionTests(unittest.TestCase):
    def test_nonfinite_numbers_are_quarantined(self):
        bad = [
            '{"id": NaN}',
            '{"id": Infinity}',
            '{"id": -Infinity}',
            '{"id": 1e999}',
            '{"id": 1, "extra": [NaN]}',
        ]
        valid = '{"id": 42, "amount": 12.5}'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "payments.jsonl").write_text(
                "\n".join([*bad, valid, '{"note": "NaN"}']) + "\n",
                encoding="utf-8",
            )
            parsed = list(records(path, "payments"))
        self.assertEqual(len(parsed), len(bad) + 2)
        for line, (payload, error) in zip(bad, parsed[:len(bad)]):
            with self.subTest(line=line):
                self.assertTrue(error)
                self.assertEqual(payload, {"raw": line})
                json.dumps(payload, allow_nan=False)
        self.assertEqual(parsed[-2], ({"id": 42, "amount": 12.5}, ""))
        self.assertEqual(parsed[-1], ({"note": "NaN"}, ""))

    def test_existing_invalid_json_and_array_remain_quarantined(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "shipments.jsonl").write_text("{broken\n[]\n", encoding="utf-8")
            parsed = list(records(path, "shipments"))
        self.assertEqual(len(parsed), 2)
        self.assertTrue(all(error for _, error in parsed))
        self.assertEqual(parsed[0][0], {"raw": "{broken"})
        self.assertEqual(parsed[1][0], {"raw": "[]"})

    def test_csv_extraction_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "categories.csv").write_text("id,name\n1,Books\n", encoding="utf-8")
            self.assertEqual(list(records(path, "categories")), [({"id": "1", "name": "Books"}, "")])
