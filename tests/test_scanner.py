import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cv2
import numpy as np

from document_scanner.preview import preview

MAIN = Path(__file__).resolve().parents[1] / "main.py"


class ScannerRegressionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.image = np.zeros((200, 300, 3), dtype=np.uint8)
        cv2.rectangle(self.image, (40, 30), (260, 170), (255, 255, 255), -1)

    def run_cli(self, *args):
        path = self.root / "문서.png"
        path.write_bytes(cv2.imencode(".png", self.image)[1].tobytes())
        return subprocess.run([sys.executable, str(MAIN), str(path), "--no-gui", *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_explicit_output_preserves_existing_file(self):
        result = self.run_cli("-o", "scan.png")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = self.root / "scan.png"
        self.assertIsNotNone(cv2.imread(str(output)))
        output.write_bytes(b"existing file")
        self.assertNotEqual(self.run_cli("-o", "scan.png").returncode, 0)
        self.assertEqual(output.read_bytes(), b"existing file")

    def test_pdf_export_preserves_existing_scan(self):
        result = self.run_cli("-o", "문서.PDF")
        self.assertEqual(result.returncode, 0, result.stderr)
        path = self.root / "문서.PDF"
        pdf = path.read_bytes()
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertIn(b"/Subtype /Image", pdf)
        self.assertRegex(pdf, rb"/Count\s+1\b")
        self.assertNotEqual(self.run_cli("-o", "문서.PDF").returncode, 0)
        self.assertEqual(path.read_bytes(), pdf)

    def test_default_output_created_only_for_detected_document(self):
        self.image[:] = 0
        self.assertNotEqual(self.run_cli().returncode, 0)
        self.assertFalse((self.root / "outputs").exists())
        cv2.rectangle(self.image, (40, 30), (260, 170), (255, 255, 255), -1)
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list(self.root.glob("outputs/scans/*/문서_scan.png"))), 1)

    def test_preview_saves_only_on_request_with_applied_parameters(self):
        # GUI 호출만 대체하고 스캔과 파일 저장은 실제 경로로 실행한다.
        with patch("document_scanner.preview.cv2", wraps=cv2) as gui:
            for name in ("namedWindow", "imshow", "createTrackbar", "destroyAllWindows"):
                getattr(gui, name).return_value = None
            gui.WND_PROP_VISIBLE = cv2.WND_PROP_VISIBLE
            gui.INTER_AREA = cv2.INTER_AREA
            gui.getWindowProperty.return_value = 1
            gui.getTrackbarPos.side_effect = [2, 50, 150] * 2 + [3, 60, 160] * 2
            gui.waitKey.side_effect = list(map(ord, "qssq"))
            output = self.root / "scans" / "doc.png"
            preview(self.image, output, 5, 50, 150)
            self.assertFalse(output.parent.exists())
            preview(self.image, output, 5, 50, 150)
        directory, = output.parent.iterdir()
        self.assertEqual(sorted(p.name for p in directory.iterdir()),
                         ["doc_001_blur5_low50_high150.png", "doc_002_blur7_low60_high160.png"])
