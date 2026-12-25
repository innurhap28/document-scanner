import csv
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from document_scanner.evaluate import REVIEWS, evaluate

_ARCHIVE = Path(os.environ.get("SCANNER_TEST_ZIP", "cv19_test_images.zip"))


class EvaluationRegressionTests(unittest.TestCase):
    @unittest.skipUnless(_ARCHIVE.is_file(), "표준 평가 ZIP을 지정하면 실행합니다.")
    def test_standard_dataset_matches_reviewed_results_and_brightness(self):
        with TemporaryDirectory() as temp:
            evaluate(_ARCHIVE, Path(temp))
            run, = Path(temp).iterdir()
            fields = ("image_sha256", "setting", "result_signature", "verdict", "group")
            reviewed = _read_csv(REVIEWS)
            actual = _read_csv(run / "results.csv")
            self.assertEqual(len(actual), 140)
            self.assertCountEqual([tuple(row[k] for k in fields) for row in actual],
                                  [tuple(row[k] for k in fields) for row in reviewed])
            brightness = _read_csv(run / "brightness_summary.csv")
            self.assertEqual(
                [(row["group"], int(row["images"]), round(float(row["mean_gray"]), 1),
                  round(float(row["dark_percent"]), 1)) for row in brightness],
                [("정면", 5, 208.3, 3.8), ("어려운 조건", 15, 144.4, 18.3)],
            )


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))
