import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "kao"


class TestCLI(unittest.TestCase):
    def test_list_count(self):
        proc = subprocess.run([str(BIN), "list"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.splitlines()
        from kao.db import load

        self.assertEqual(len(lines), load().count)

    def test_random_happy(self):
        from kao.db import load
        from kao.search import search

        db = load()
        happy_faces = {db.face(i) for i in search("happy", db)}
        proc = subprocess.run([str(BIN), "--random", "happy"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(proc.stdout.strip(), happy_faces)

    def test_json_valid(self):
        proc = subprocess.run([str(BIN), "--json"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertIsInstance(data, list)
        if data:
            self.assertIn("text", data[0])
            self.assertIn("tags", data[0])
            self.assertIn("category", data[0])

    def run_kao(self, *args):
        return subprocess.run([str(BIN), *args], cwd=str(ROOT), capture_output=True, text=True)

    def test_top_n(self):
        from kao.db import load
        from kao.search import search

        db = load()
        want = [db.face(i) for i in search("tag:happy", db, limit=3)]
        proc = self.run_kao("-n", "3", "tag:happy")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), want)
        # -n after the query and the -nN form
        self.assertEqual(self.run_kao("tag:happy", "-n3").stdout.splitlines(), want)

    def test_random_n_distinct(self):
        from kao.db import load
        from kao.search import search

        db = load()
        happy = {db.face(i) for i in search("happy", db)}
        proc = self.run_kao("--random", "-n", "5", "happy")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertEqual(len(lines), 5)
        self.assertEqual(len(set(lines)), 5)
        self.assertTrue(set(lines) <= happy)

    def test_random_n_more_than_matches(self):
        from kao.db import load
        from kao.search import search

        db = load()
        query = "tag:%s" % db.words()[min(range(len(db.words())), key=db.tag_count)]
        want = {db.face(i) for i in search(query, db)}
        lines = self.run_kao("--random", "-n", str(len(want) + 5), query).stdout.splitlines()
        self.assertEqual(sorted(lines), sorted(want))

    def test_json_n(self):
        proc = self.run_kao("--json", "-n", "2", "happy")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(json.loads(proc.stdout)), 2)

    def test_tags_n(self):
        proc = self.run_kao("--tags", "-n", "3")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = [line.split("\t") for line in proc.stdout.splitlines()]
        self.assertEqual(len(rows), 3)
        counts = [int(c) for _, c in rows]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_n_errors(self):
        for args in (["-n", "0"], ["-n", "x", "happy"], ["-n"], ["list", "-n", "3"]):
            self.assertEqual(self.run_kao(*args).returncode, 2, args)

    def test_n_no_match(self):
        self.assertEqual(self.run_kao("-n", "3", "zzqqxxnomatch").returncode, 1)
        self.assertEqual(self.run_kao("--tags", "zzqqxxnomatch").returncode, 1)

    def test_max_width(self):
        from kao.db import load
        from kao.search import search

        db = load()
        want = [db.face(i) for i in search("happy", db) if db.width(i) <= 6][:10]
        proc = self.run_kao("-n", "10", "--max-width", "6", "happy")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), want)
        self.assertEqual(self.run_kao("happy", "--max-width=6", "-n10").stdout.splitlines(), want)

    def test_max_width_random_json(self):
        from kao.db import load
        from kao.search import search

        db = load()
        narrow = {db.face(i) for i in search("happy", db) if db.width(i) <= 6}
        lines = self.run_kao("--random", "-n", "5", "--max-width", "6", "happy").stdout.splitlines()
        self.assertEqual(len(lines), 5)
        self.assertTrue(set(lines) <= narrow)
        data = json.loads(self.run_kao("--json", "-n", "3", "--max-width", "6", "happy").stdout)
        self.assertEqual(len(data), 3)
        self.assertTrue({d["text"] for d in data} <= narrow)

    def test_max_width_errors(self):
        for args in (["--max-width", "0", "x"], ["--max-width"], ["--max-width=x"], ["--tags", "--max-width", "5"]):
            self.assertEqual(self.run_kao(*args).returncode, 2, args)
        self.assertEqual(self.run_kao("--max-width", "1", "tag:happy").returncode, 1)

    def test_unknown_flag(self):
        proc = subprocess.run([str(BIN), "--nope"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
