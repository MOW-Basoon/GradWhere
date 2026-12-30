import unittest
import json
from gradwhere import ROOT, read, packet


class GradWhereTests(unittest.TestCase):
    def test_graph_pairs(self):
        for folder in ROOT.iterdir():
            if not folder.is_dir():
                continue
            a, b = [read(folder.name, v) for v in ("basic", "expanded")]
            self.assertEqual(a["field"], folder.name)
            self.assertEqual(set(b) - set(a), {"experience", "papers"})
            for k in a:
                if k != "relations":
                    self.assertEqual(a[k], b[k])
            self.assertNotIn("experience", a["relations"])
            for key in ("faculty", "programs"):
                self.assertEqual(len({x["id"] for x in a[key]}), len(a[key]))
            ids = {x["id"] for x in a["faculty"]}
            self.assertTrue(set(b["experience"]) <= ids)
            for t in a["faculty"]:
                self.assertRegex(t["source"], "^https://")
                self.assertNotIn("doctorate", t)
                self.assertNotIn("advisors", t)
            for p in b["papers"]:
                self.assertTrue(set(p["authors"]) <= ids)
                self.assertGreaterEqual(len(set(p["authors"])), 2)
                self.assertRegex(p["source"], "^https://")
            for e in b["experience"].values():
                self.assertRegex(e["doctorate"][1], "^https://")
            for t in a["programs"]:
                self.assertIn(str(t["ref"]), a["sources"])
                for c in t["curriculum"]:
                    self.assertIn(str(c["ref"]), a["sources"])
                    self.assertTrue(c["title"].strip())
            self.assertNotRegex(json.dumps(b, ensure_ascii=False),
                                r"[\w.+-]+@[\w.-]+\.\w+|01[016789]-\d{3,4}-\d{4}|[A-Za-z]:\\+Users")

    def test_matched_queries(self):
        cases = [("statistics", "기계학습 생존분석", "고급생존분석", "이재용"),
                 ("sociology", "사회조사방법론", "계량분석", "김홍중")]
        for f, topic, course, neighbor in cases:
            a, b = [packet(read(f, v), "서울대학교", topic, course)
                    for v in ("basic", "expanded")]
            self.assertEqual(a, {k: b[k] for k in a})
            for version, result in [("basic", a), ("expanded", b)]:
                sample = ROOT.parent / "examples" / f / f"{version}.json"
                self.assertEqual(json.loads(sample.read_text(encoding="utf8")), result)
            self.assertTrue(any(p["curriculum"] for p in a["programs"]))
            self.assertIn(neighbor, [t["name"] for t in b["neighbors"]])
            self.assertNotIn(neighbor, [t["name"] for t in b["faculty"]])

    def test_all_observed_queries(self):
        from evidence_check import measure
        for folder in ROOT.iterdir():
            if folder.is_dir() and (folder / "basic.json").is_file():
                total, added, neighbors, missing = measure(folder.name)
                self.assertGreater(total, 0)
                self.assertLessEqual(neighbors, added)
                self.assertLessEqual(added, total)
                self.assertLessEqual(missing, total)

    def test_no_inferred_neighbors(self):
        p = packet(read("statistics", "expanded"), "서울대학교", "일치하지않는검색어", "고급생존분석")
        self.assertEqual([p[k] for k in ["neighbors","papers","faculty"]], [[],[],[]])
        self.assertTrue(p["programs"])
        self.assertTrue(all("대학원" in t["kind"] and t["group"] != "관련 후보"
                            for t in p["programs"]))
