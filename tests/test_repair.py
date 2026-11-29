import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from compiler.cli.app import main
from compiler.repair import repair_source


class RepairTests(unittest.TestCase):
    def test_missing_colon_preview_and_save(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory, "broken.py")
            output = Path(directory, "reviewed.py")
            source = "if True # condition\n    print(7)\n"
            original.write_text(source)
            self.assertEqual(main([str(original), "--heal", "--heal-output", str(output)]), 0)
            self.assertEqual(original.read_text(), source)
            self.assertIn(":", output.read_text().splitlines()[0])
            output.write_text("keep")
            self.assertEqual(main([str(original), "--heal", "--heal-output", str(output)]), 1)
            self.assertEqual(output.read_text(), "keep")

    @patch("compiler.repair.HTTPConnection")
    def test_valid_input_skips_model(self, connection):
        source = "print(7)\n"
        self.assertEqual(repair_source(source, "test.py", "owned", "local"), source)
        connection.assert_not_called()

    @patch("compiler.repair.HTTPConnection")
    def test_validates_model_edits(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        for edit in ("print(7)", "print(", "pass\npass", None):
            response.read.return_value = json.dumps({"response": json.dumps({"replacement": edit})}).encode()
            if edit == "print(7)":
                self.assertEqual(repair_source("print(7 7)\n", "test.py", "cpython", "local"), edit + "\n")
            else:
                with self.assertRaises(ValueError):
                    repair_source("print(7 7)\n", "test.py", "cpython", "local")
