import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MAIN_SCRIPT = Path(__file__).resolve().parent / "main.py"


def run_main(work_dir, *args):
    """Run main.py with work_dir as the current directory.

    main.py writes open_requests.csv relative to the current directory,
    so the CSV lands in the temp directory, not the project.
    """
    return subprocess.run(
        [sys.executable, str(MAIN_SCRIPT), *args],
        cwd=work_dir,
        capture_output=True,
        text=True,
    )


class TestExport(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.work_dir = Path(self._temp.name)
        self.csv_path = self.work_dir / "open_requests.csv"

    def test_successful_export(self):
        result = run_main(self.work_dir)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.csv_path.exists())

        # newline="" keeps the raw bytes, so quoting can be checked exactly.
        with open(self.csv_path, newline="", encoding="utf-8") as f:
            raw = f.read()
        lines = raw.splitlines()

        self.assertEqual(lines[0], "id,title")
        self.assertEqual(len(lines), 3)  # header + exactly two records
        # Original order: R1 first, then R3. R2 (closed) is absent.
        self.assertEqual(lines[1], "R1,Check meter")
        # The comma in the title forces quotes around the whole field.
        self.assertEqual(lines[2], 'R3,"Review pump, then log"')

    def test_page_2_failure_keeps_existing_csv(self):
        original = b"id,title\nOLD1,Old record\n"
        self.csv_path.write_bytes(original)

        result = run_main(self.work_dir, "--fail-page-2")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("/requests?page=2", result.stderr)
        self.assertIn("503", result.stderr)
        self.assertEqual(self.csv_path.read_bytes(), original)

    def test_page_2_failure_creates_no_csv(self):
        result = run_main(self.work_dir, "--fail-page-2")

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.csv_path.exists())


if __name__ == "__main__":
    unittest.main()
