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
            self.assertEqual(set(b) - set(a), {"experience", "papers", "network", "cv", "neighbor_profiles", "peers",
                                              "chair_peers", "lineage"})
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

    def test_lineage(self):
        for field in ("statistics", "sociology"):
            graph = read(field, "expanded")
            faculty = {row["id"]: row for row in graph["faculty"]}
            for uid, people in graph["lineage"].items():
                self.assertEqual(len(people), len({(p["faculty_id"], p["advisor"]) for p in people}))
                for p in people:
                    other = p["faculty_id"]
                    self.assertNotEqual(uid, other)
                    self.assertEqual(p["research"], faculty[other]["research"])
                    self.assertTrue(p["institution"])
                    self.assertGreaterEqual(len(set(p["sources"])), 2)
                    for key in (uid, other):
                        self.assertIn(p["advisor"], graph["experience"][key]["advisors"])
                    self.assertTrue(any(q["faculty_id"] == uid and q["advisor"] == p["advisor"]
                                        for q in graph["lineage"][other]))
                    self.assertEqual(p["overlap"], any(
                        q.get("faculty_id") == other and p["advisor"] == q["advisor"]
                        for q in graph["peers"].get(uid, [])))
        g = read("statistics", "expanded")
        k = "statistics|성균관대학교|이근백"
        self.assertFalse(g["lineage"][k][0]["overlap"])
        self.assertNotIn(k, g["peers"])

    def test_distinct_committee_evidence(self):
        for field in ("statistics", "sociology"):
            graph = read(field, "expanded")
            for uid, people in graph["chair_peers"].items():
                self.assertEqual(len({p["name"] for p in people}), len(people))
                for p in people:
                    self.assertIn(p["chair"], graph["experience"][uid]["committee_chairs"])
                    self.assertTrue(p["research"])
                    self.assertIsInstance(p["evidence_year"], int)
                    self.assertGreaterEqual(len(set(p["sources"])), 3)
                    for url in p["sources"]:
                        self.assertRegex(url, "^https://")
        a, b = [packet(read("sociology", v), "서울대학교", "젠더불평등", "") for v in ("basic", "expanded")]
        k = "sociology|서울대학교|권오재"
        self.assertNotIn("chair_peers", a)
        self.assertNotIn(k, b["peers"])
        self.assertIn("In Jeong Hwang", [x["name"] for x in b["chair_peers"][k]])

    def test_faculty_index(self):
        from faculty_coverage import COLUMNS, export, rows, safe_cell
        self.assertEqual(safe_cell(" =1"), "' =1")
        for field in ("statistics", "sociology"):
            graph = read(field, "expanded")
            self.assertEqual(export(graph), (ROOT / field / "evidence.csv").read_text(encoding="utf8"))
            output = list(rows(graph))
            self.assertEqual(len(output), len(graph["faculty"]))
            self.assertTrue(all(len(row) == len(COLUMNS) for row in output))
            for row in graph["faculty"]:
                if row.get("lab"):
                    self.assertRegex(row["lab"][1], "^https://")
            for uid, papers in graph["network"].items():
                dois = [p["doi"].casefold() for p in papers if p.get("doi")]
                self.assertEqual(len(dois), len(set(dois)), uid)

    def test_review_queue_is_separate_from_graphs(self):
        import csv
        for field in ("statistics", "sociology"):
            graph = read(field, "expanded")
            faculty = {entry["id"]: entry for entry in graph["faculty"]}
            published = {(uid, w["source"]) for uid, works in graph["network"].items() for w in works}
            published.update((uid, p["source"]) for p in graph["papers"] for uid in p["authors"])
            seen = set()
            with (ROOT / field / "review.csv").open(encoding="utf8", newline="") as stream:
                rows = csv.reader(stream)
                next(rows)
                for uid, org, year, title, ref, url in rows:
                    self.assertEqual(ref, faculty[uid]["source"])
                    self.assertTrue(org and title and year.isdigit())
                    self.assertTrue(url.startswith("https://www.kci.go.kr/"))
                    self.assertNotIn((uid, url), published | seen)
                    self.assertFalse(title.lstrip().startswith(("=", "-", "+", "@")))
                    seen.add((uid, url))

    def test_publication_identity_evidence(self):
        for field in ("statistics", "sociology"):
            graph = read(field, "expanded")
            for uid, works in graph["network"].items():
                for work in works:
                    if not work.get("basis"):
                        continue
                    self.assertIn(work["basis"], {"department", "collaboration", "publication"})
                    self.assertTrue(work["anchor"].startswith("https://"))
                    self.assertTrue(work["affiliation"])
                    if work["basis"] == "collaboration":
                        self.assertTrue(work["collaboration_source"].startswith("https://"))
        q = ("부산대학교", "공간통계학", "")
        a, b = (packet(read("statistics", v), *q) for v in ("basic", "expanded"))
        self.assertEqual(a["faculty"], b["faculty"])
        self.assertNotIn("neighbors", a)
        self.assertIn("이동혁", [t["name"] for t in b["neighbors"]])

    def test_shared_advisor_across_degree_programs(self):
        b = packet(read("statistics", "expanded"), "서울대학교", "인과관계추론", "")
        uid = "statistics|서울대학교|이권상"
        self.assertIn("Edward H. Kennedy", [t["name"] for t in b["peers"][uid]])
        self.assertNotIn("Edward H. Kennedy", [t["name"] for t in b["neighbors"]])

    def test_verified_shared_supervision(self):
        query = ("동국대학교", "생물통계", "")
        a, b = [packet(read("statistics", v), *query) for v in ("basic", "expanded")]
        self.assertNotIn("lineage", a)
        k = "statistics|동국대학교|박주현"
        self.assertTrue(any(p["faculty_id"].endswith("|정연승") and p["overlap"]
                            for p in b["lineage"][k]))
        self.assertTrue(any(p["name"] == "Yeonseung Chung" and p["periods"] == [[2005, 2008]] * 2
                            for p in b["peers"][k]))

    def test_readable_network_tables(self):
        import csv
        import io
        from faculty_coverage import network_index, training_index
        for field in ("statistics", "sociology"):
            graph = read(field, "expanded")
            for stem, generate in (("training", training_index), ("publications", network_index)):
                expected = generate(graph)
                self.assertEqual(expected, (ROOT / field / f"{stem}.csv").read_text(encoding="utf8"))
                columns, *records = csv.reader(io.StringIO(expected))
                self.assertTrue(all(len(row) == len(columns) for row in records))
                self.assertTrue(all(not value.lstrip().startswith(("=", "+", "-", "@"))
                                    for row in records for value in row))
                if stem == "publications":
                    self.assertEqual(len(records), sum(map(len, graph["network"].values())))
                    self.assertTrue(all(row[4] and row[-1].startswith("https://") for row in records))
                else:
                    count = sum(1 for uid, people in graph["peers"].items()
                                for person in people if "faculty_id" not in person or uid < person["faculty_id"])
                    self.assertEqual(sum("시기 중첩" in row[0] and "미확인" not in row[0]
                                         for row in records), count)
                    self.assertEqual(sum("위원장" in row[0] for row in records),
                                     sum(map(len, graph["chair_peers"].values())))
                    self.assertTrue(all(row[-1].startswith("https://") for row in records))

    def test_independent_peer_and_publication_evidence(self):
        graph = read("statistics", "expanded")
        uid = "statistics|한국개발연구원국제정책대학원대학교|박재혁"
        members = graph["peers"][uid]
        peer = next(person for person in members if person["name"] == "Elise Jing")
        self.assertTrue(any(peer["name"] in {x[0] for x in work["coauthors"]}
                            for work in graph["network"][uid]))
        self.assertTrue(peer["activity"][1].startswith("https://doi.org/"))
        self.assertNotIn(peer["activity"][1], peer["sources"])
        query = ("한국개발연구원국제정책대학원대학교", "네트워크 분석", "Introduction to Network Science")
        for version in ("basic", "expanded"):
            result = packet(read("statistics", version), *query, adjacent=True)
            sample = ROOT.parent / "examples" / "network" / f"{version}.json"
            self.assertEqual(result, json.loads(sample.read_text(encoding="utf8")))
            self.assertTrue(any(p["curriculum"] for p in result["programs"]))
            self.assertEqual("peers" in result, version == "expanded")

    def test_school_index(self):
        from faculty_coverage import school_index
        graphs = [read(f, "expanded") for f in ("statistics", "sociology")]
        self.assertEqual(school_index(graphs), (ROOT.parent / "COVERAGE.md").read_text(encoding="utf8"))

    def test_portable_peer_examples(self):
        cases = [("statistics", "cohort", "동국대학교", "생물통계", "생물통계"),
                 ("sociology", "columbia", "고려대학교", "사회연결망분석", "사회연결망분석"),
                 ("sociology", "committee", "서울대학교", "젠더불평등", "계량분석")]
        for field, directory, school, topic, course in cases:
            for version in ("basic", "expanded"):
                result = packet(read(field, version), school, topic, course)
                sample = ROOT.parent / "examples" / directory / f"{version}.json"
                self.assertEqual(result, json.loads(sample.read_text(encoding="utf8")))
                if directory == "columbia":
                    key = "sociology|고려대학교|신은경"
                    names = [peer["name"] for peer in result.get("peers", {}).get(key, [])]
                    self.assertEqual(names, ["Sang Won Han"] if version == "expanded" else [])
                self.assertTrue(any(p["curriculum"] for p in result["programs"]))
