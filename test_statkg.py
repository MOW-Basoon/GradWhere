import unittest

from statkg import Graph, load


class StatKGTest(unittest.TestCase):
    def setUp(self):
        self.data, self.links, _ = load()
        self.g = Graph(self.data, self.links)

    def test_other_instructor(self):
        result = self.g.compare("생존분석", "시계열분석", "2026-1")
        row = next(r for r in result if r["id"] == "E01")
        self.assertIn("E02", {e["h"] for e in row["courses"]})
        self.assertTrue(all(self.g.units[e["h"]] == r["unit"]
                            for r in result for e in r["courses"]))

    def test_missing_term_keeps_candidates(self):
        rows = self.g.compare("큐잉이론", "", "1900-1")
        self.assertTrue(rows)
        self.assertTrue(all(not r["courses"] for r in rows))

    def test_exploration_does_not_change_base(self):
        a = self.g.compare("다단계지식그래프추론")
        b = self.g.compare("다단계지식그래프추론", expanded=True)
        self.assertEqual(a, [dict(r, clues=[]) for r in b])
        clue = next(c for r in b if r["id"] == "U07" for c in r["clues"] if c["id"] == "U04")
        self.assertEqual(clue["id"], "U04")
        self.assertNotIn("합성데이터", clue["topics"])
        self.assertIn("변수선택", clue["topics"])

    def test_direction(self):
        edge = self.links[0]
        self.assertIn(edge["from"], [v for v, _ in self.g.neighbors[edge["to"]]])
        g = Graph(self.data, [dict(edge, relation="지도받음")])
        self.assertNotIn(edge["to"], g.neighbors)

    def test_evidence_required(self):
        with self.assertRaises(ValueError):
            Graph(self.data, [dict(self.links[0], source="")])

    def test_no_transfer_of_unverified_topics(self):
        rows = self.g.compare("생존분석", expanded=True, paper_only=True)
        verified = [(r["id"], c["id"], t) for r in rows for c in r["clues"] for t in c["topics"]]
        self.assertIn(("S01", "S12", "베이즈통계"), verified)
        self.assertNotIn(("S01", "U07", "금융장기예측"), verified)

    def test_all_fields(self):
        from compare import run
        results = run(self.data, self.links)
        self.assertEqual(set(results), {e["t"] for e in self.data["edges"] if e["r"] == "연구분야"})


if __name__ == "__main__":
    unittest.main()
