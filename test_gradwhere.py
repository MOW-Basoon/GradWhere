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
            self.assertEqual(set(b) - set(a), {"experience", "papers", "network", "cv", "neighbor_profiles", "peers"})
            for k in a:
                if k != "relations":
                    self.assertEqual(a[k], b[k])
            self.assertNotIn("experience", a["relations"])
            for key in ("faculty", "programs"):
                self.assertEqual(len({x["id"] for x in a[key]}), len(a[key]))
            ids = {x["id"] for x in a["faculty"]}
            self.assertTrue(set(b["experience"]) <= ids)
            self.assertTrue(set(b["network"]) <= ids)
            self.assertTrue(set(b["cv"]) <= ids)
            for entries in b["network"].values():
                for record in entries:
                    self.assertIn(record["evidence"], {"profile_doi", "profile_citation"})
                    self.assertTrue(record["coauthors"])
                    self.assertTrue(record["title"])
                    self.assertRegex(record["source"], "^https://")
                    if record["evidence"] != "profile_citation":
                        self.assertRegex(record["doi"], "^https://doi.org/10[.]")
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

    def test_advisors(self):
        for field in ("statistics", "sociology"):
            g = read(field, "expanded")
            for uid, profiles in g["neighbor_profiles"].items():
                for person in profiles:
                    self.assertIn(person["name"], g["experience"][uid][person["relation"]])
                    for key in ("source", "relation_source"):
                        self.assertRegex(person[key], "^https://")
        for version in ("basic", "expanded"):
            result = packet(read("statistics", version), "서울대학교", "위상자료분석", "통계적 기계학습")
            sample = ROOT.parent / "examples" / "advisor" / f"{version}.json"
            self.assertEqual(result, json.loads(sample.read_text(encoding="utf8")))
            if version == "basic":
                self.assertNotIn("neighbor_profiles", result)
        self.assertEqual(list(result["neighbor_profiles"]), ["statistics|서울대학교|김지수"])
        people = result["neighbor_profiles"]["statistics|서울대학교|김지수"]
        self.assertIn("Larry Wasserman", [p["name"] for p in people])
        self.assertTrue(any(p["curriculum"] for p in result["programs"]))

    def test_peers(self):
        for field in ("statistics", "sociology"):
            graph = read(field, "expanded")
            for uid, people in graph["peers"].items():
                self.assertEqual(len(people), len({p["name"] for p in people}))
                for p in people:
                    self.assertIn(p["advisor"], graph["experience"][uid]["advisors"])
                    if "faculty_id" in p:
                        reverse_link = graph["peers"][p["faculty_id"]]
                        self.assertTrue(any(
                            other.get("faculty_id") == uid and
                            other["periods"] == p["periods"][::-1] and
                            other["advisor"] == p["advisor"] for other in reverse_link))
                    (a, b), (c, d) = p["periods"]
                    self.assertLess(max(a, c), min(b, d))
                    self.assertGreaterEqual(len(set(p["sources"])), 3)
                    for url in p["sources"]:
                        self.assertRegex(url, "^https://")
                    if "activity" in p:
                        self.assertRegex(p["activity"][1], "^https://")
        q = ("서울대학교", "위상자료분석", "통계적 기계학습")
        self.assertNotIn("peers", packet(read("statistics", "basic"), *q))
        result = packet(read("statistics", "expanded"), *q)
        self.assertEqual(list(result["peers"]), ["statistics|서울대학교|김지수"])
        self.assertIn("Yen-Chi Chen", [p["name"] for p in next(iter(result["peers"].values()))])
        self.assertFalse(packet(read("statistics", "expanded"), "서울대학교", "없는주제", "")["peers"])

    def test_related_departments(self):
        graph = read("statistics", "expanded")
        q = ("한국과학기술원", "데이터사이언스", "")
        self.assertFalse(packet(graph, *q)["faculty"])
        self.assertTrue(packet(graph, *q, adjacent=True)["faculty"])

    def test_all_observed_queries(self):
        from evidence_check import measure
        for folder in ROOT.iterdir():
            if folder.is_dir() and (folder / "basic.json").is_file():
                total, added, neighbors, missing, peers = measure(folder.name)
                self.assertGreater(total, 0)
                self.assertLessEqual(neighbors, added)
                self.assertLessEqual(peers, neighbors)
                self.assertLessEqual(added, total)
                self.assertLessEqual(missing, total)

    def test_academic_path(self):
        q = ("이화여자대학교", "근접인과추론", "생존분석")
        a, b = [packet(read("statistics", v), *q) for v in ("basic", "expanded")]
        self.assertEqual(a, {k: b[k] for k in a})
        uid = "statistics|이화여자대학교|유명훈"
        self.assertIn("Xu Shi", b["experience"][uid]["postdoc_mentors"])
        self.assertTrue(any(name == "Xu Shi" and "University of Michigan" in affiliations
                            for work in b["network"][uid] for name, affiliations in work["coauthors"]))

    def test_candidates_stay_out_of_packets(self):
        result = packet(read("statistics", "expanded"), "서울대학교", "", "")
        self.assertTrue(result["network"])
        self.assertFalse(any(p["evidence"] == "author_affiliation"
                             for works in result["network"].values() for p in works))

    def test_no_inferred_neighbors(self):
        p = packet(read("statistics", "expanded"), "서울대학교", "일치하지않는검색어", "고급생존분석")
        self.assertEqual([p[k] for k in ["neighbors","papers","faculty"]], [[],[],[]])
        self.assertTrue(p["programs"])
        self.assertTrue(all("대학원" in t["kind"] and t["group"] != "관련 후보"
                            for t in p["programs"]))
