import subprocess
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cv2
import numpy as np

from document_scanner.image_io import save_image
from document_scanner.preview import preview
from document_scanner.recommend import recommend
from document_scanner.scanner import DocumentNotFoundError, scan

_MAIN = Path(__file__).resolve().parents[1] / "main.py"


class ScannerRegressionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.image = np.zeros((200, 300, 3), dtype=np.uint8)
        cv2.rectangle(self.image, (40, 30), (260, 170), (255, 255, 255), -1)

    def test_explicit_output_preserves_existing_file(self):
        result = self._run_cli("-o", "scan.png")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = self.root / "scan.png"
        self.assertIsNotNone(cv2.imread(str(output)))
        output.write_bytes(b"existing file")
        self.assertNotEqual(self._run_cli("-o", "scan.png").returncode, 0)
        self.assertEqual(output.read_bytes(), b"existing file")

    def test_failed_write_allows_retry_at_same_path(self):
        output = self.root / "scan.png"
        open_file = Path.open

        @contextmanager
        def interrupted_write(path, mode):
            with open_file(path, mode) as stream:
                yield stream
                raise OSError("flush failed")

        with patch.object(Path, "open", interrupted_write):
            with self.assertRaisesRegex(OSError, "flush failed"):
                save_image(output, self.image)

        self.assertFalse(output.exists())
        save_image(output, self.image)
        np.testing.assert_array_equal(cv2.imread(str(output)), self.image)

    def test_default_output_created_only_for_detected_document(self):
        self.image[:] = 0
        cv2.circle(self.image, (150, 100), 70, (255, 255, 255), -1)
        failure = self._run_cli()
        self.assertEqual(failure.returncode, 1)
        self.assertIn("DocumentNotFoundError", failure.stderr)
        self.assertFalse((self.root / "outputs").exists())
        cv2.rectangle(self.image, (40, 30), (260, 170), (255, 255, 255), -1)
        result = self._run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list(self.root.glob("outputs/scans/*/문서_scan.png"))), 1)

    def test_preview_reports_undetected_document_on_exit(self):
        self.image[:] = 0
        with patch("document_scanner.preview.cv2") as gui, patch("document_scanner.preview._show"):
            gui.getWindowProperty.return_value = 1
            gui.getTrackbarPos.side_effect = [2, 50, 150]
            gui.waitKeyEx.return_value = ord("q")
            with self.assertRaises(DocumentNotFoundError):
                preview(self.image, self.root / "scan.png", 5, 50, 150)
            gui.destroyAllWindows.assert_called_once()
        self.assertFalse(list(self.root.iterdir()))

    def test_preview_saves_only_on_request_with_applied_parameters(self):
        # GUI 호출만 대체하고 스캔과 파일 저장은 실제 경로로 실행한다.
        with patch("document_scanner.preview.cv2", wraps=cv2) as gui, \
                patch("document_scanner.preview.recommend", return_value=(9, 40, 120)) as suggest:
            for name in ("namedWindow", "imshow", "createTrackbar", "destroyAllWindows"):
                getattr(gui, name).return_value = None
            gui.WND_PROP_VISIBLE = cv2.WND_PROP_VISIBLE
            gui.INTER_AREA = cv2.INTER_AREA
            gui.FONT_HERSHEY_SIMPLEX = cv2.FONT_HERSHEY_SIMPLEX
            gui.LINE_AA = cv2.LINE_AA
            gui.setTrackbarPos.return_value = None
            gui.getWindowProperty.return_value = 1
            gui.getTrackbarPos.side_effect = [2, 50, 150] * 2 + [3, 60, 160] * 2 + [4, 40, 120] * 2
            gui.waitKeyEx.side_effect = list(map(ord, "qsSㄱㄴㅂ"))
            output = self.root / "scans" / "doc.png"
            preview(self.image, output, 5, 50, 150)
            suggest.assert_called_once_with(self.image)
            self.assertFalse(output.parent.exists())
            suggest.reset_mock()
            preview(self.image, output, 5, 50, 150)
            suggest.assert_called_once_with(self.image)
            self.assertEqual([call.args for call in gui.setTrackbarPos.call_args_list],
                             [("Blur (2n+1)", "Contours", 4), ("Canny low", "Contours", 40),
                              ("Canny high", "Contours", 120)])
            self.assertEqual([call.args[2] for call in gui.createTrackbar.call_args_list], [2, 50, 150] * 2)
            captions = [call.args[1] for call in gui.putText.call_args_list]
            self.assertIn("RECOMMENDED", captions)
            self.assertIn("[R] Apply recommended [S] Save [Q] Quit", captions)
        directory, = output.parent.iterdir()
        self.assertEqual(sorted(p.name for p in directory.iterdir()),
                         ["doc_001_blur5_low50_high150.png", "doc_002_blur7_low60_high160.png",
                          "doc_003_blur9_low40_high120.png"])
        saved = cv2.imread(str(directory / "doc_003_blur9_low40_high120.png"), cv2.IMREAD_GRAYSCALE)
        np.testing.assert_array_equal(saved, scan(self.image, 9, 40, 120).result)

    def test_recommendation_responds_to_noise_and_contrast(self):
        flat = np.full((64, 64), 128, np.uint8)
        noisy = np.random.default_rng(7).normal(128, 25, flat.shape).astype(np.uint8)
        def settings(gray):
            return recommend(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))

        self.assertGreater(settings(noisy)[0], settings(flat)[0])
        flat[:, 32:] = 138
        weak_high = settings(flat)[2]
        flat[:, 32:] = 200
        _, low, high = settings(flat)
        self.assertGreater(high, weak_high)
        self.assertTrue(0 <= low < high <= 255)

    def _run_cli(self, *args):
        path = self.root / "문서.png"
        path.write_bytes(cv2.imencode(".png", self.image)[1].tobytes())
        return subprocess.run([sys.executable, str(_MAIN), str(path), "--no-gui", *args],
                              cwd=self.root, capture_output=True, text=True)
