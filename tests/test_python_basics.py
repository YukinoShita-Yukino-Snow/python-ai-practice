import json
from pathlib import Path
import tempfile
import unittest

from exercises.python_basics.functions import calc_data, calculate, divide
from exercises.python_basics.control_flow import score_level
from exercises.python_basics.lists import merge_unique
from exercises.python_basics.file_io import copy_text
from exercises.python_basics.json_io import save_user, load_user


class BasicsTests(unittest.TestCase):
    def test_statistics_and_options(self):
        self.assertEqual(calc_data(1, 2, 2, digits=2), (1, 2, 1.67))
        with self.assertRaises(ValueError):
            calc_data()
        with self.assertRaises(TypeError):
            calc_data(1, unknown=True)

    def test_callback_and_zero(self):
        self.assertEqual(calculate(8, 2, divide), 4)
        with self.assertRaises(ValueError):
            calculate(8, 0, divide)

    def test_grade_boundaries(self):
        self.assertEqual(score_level(60), "及格")
        self.assertEqual(score_level(59), "待提高")
        with self.assertRaises(ValueError):
            score_level(101)

    def test_merge_keeps_order(self):
        self.assertEqual(merge_unique([2, 1, 2], [1, 3]), [2, 1, 3])

    def test_text_and_json_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)
            source=base/"input.txt"
            source.write_text("匿名示例\n第二行", encoding="utf-8")
            self.assertEqual(copy_text(source, base/"nested/output.txt"), source.read_text(encoding="utf-8"))
            path=base/"user.json"
            save_user({"name":"学员 A"}, path)
            self.assertEqual(load_user(path), {"name":"学员 A"})
            path.write_text("broken", encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                load_user(path)
