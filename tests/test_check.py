import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "skills/data-readiness-gate/scripts"))
from check import analyse, training_sql

def rows(leak):
    return [{"x": str(i % 7), "flag": str(i % 2) if leak else "a" if i % 3 else "b",
             "y": str(i % 2)} for i in range(100)]

class T(unittest.TestCase):
    def test_leak_blocks(self):
        verdict, _, exclude = analyse(rows(True), "y")
        self.assertEqual(verdict, "BLOCKED"); self.assertIn("flag", exclude)
    def test_clean_column_not_flagged(self):
        self.assertNotIn("flag", analyse(rows(False), "y")[2])
    def test_bad_target(self):
        with self.assertRaises(ValueError): analyse(rows(False), "nope")
    def test_sql_excludes(self):
        self.assertIn("EXCEPT (`flag`)", training_sql("p.d.m", "p.d.t", "y", ["flag"]))

if __name__ == "__main__":
    unittest.main()
