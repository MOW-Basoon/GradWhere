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
                                              "chair_peers", "lineage", "thesis_rules"})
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
                    self.assertNotIn("overlap", p)
            from triples import shared_advisors
            links = {(uid, p["advisor"], p["faculty_id"]) for uid, people in graph["lineage"].items() for p in people}
            self.assertEqual(links, shared_advisors(graph["experience"]))
            for uid, people in graph["peers"].items():
                for p in people:
                    if "faculty_id" in p:
                        self.assertIn((uid, p["advisor"], p["faculty_id"]), links)
        g = read("statistics", "expanded")
        k = "statistics|성균관대학교|이근백"
        self.assertTrue(g["lineage"][k])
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
        self.assertTrue(any(p["faculty_id"].endswith("|정연승") for p in b["lineage"][k]))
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
                    self.assertEqual(sum(row[0] == "박사과정 시기 중첩" for row in records), count)
                    self.assertEqual(sum(row[0] == "같은 지도교수" for row in records),
                                     sum(map(len, graph["lineage"].values())) // 2)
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

    def test_open_world_guidance(self):
        for field in ("statistics", "sociology"):
            for version in ("basic", "expanded"):
                result = packet(read(field, version), "없는학교", "없는주제", "")
                self.assertIn("기록이 없는 연결은 없는 관계가 아니라 모르는 관계다", result["guidance"])

    def test_likely_advisors_stay_separate(self):
        from triples import shared_advisors, triples
        for field in ("statistics", "sociology"):
            for record in read(field, "expanded")["experience"].values():
                members = {name for name, _ in record.get("committee_members", [])}
                for guess in record.get("likely_advisors", []):
                    self.assertIn(guess["name"], members)
                    self.assertNotIn(guess["name"], record.get("advisors", []))
                    self.assertTrue(guess["papers"])
                    self.assertGreaterEqual(len(set(guess["sources"])), 2)
                    if "rule" in guess:
                        self.assertIn(guess["rule"], {r["id"] for r in read(field, "expanded")["thesis_rules"]})
        guess = {"name": "C", "papers": ["논문"], "sources": ["https://a.example", "https://b.example"]}
        record = {"committee_members": [["C", "https://a.example"]], "likely_advisors": [guess]}
        self.assertFalse(shared_advisors({"A": record, "B": record}))
        graph = dict(sources={}, programs=[], faculty=[], neighbor_profiles={}, experience={"A": record})
        self.assertEqual({row[1] for row in triples(graph)}, {"hasCommitteeMember", "likelyAdvisor"})

    def test_thesis_rules(self):
        from triples import triples
        rules = read("statistics", "expanded")["thesis_rules"]
        self.assertEqual(rules, read("sociology", "expanded")["thesis_rules"])
        self.assertEqual(len({r["id"] for r in rules}), len(rules))
        for r in rules:
            self.assertTrue(r["school"] and r["scope"] and r["clause"] and r["in_force"] and r["quote"])
            self.assertGreaterEqual(r["min_members"], 2)
            self.assertIn(r["advisor_included"], (True, False, None))
            self.assertIn(r["advisor_may_chair"], (True, False, None))
            self.assertIn(r["advisor_is_chair"], (True, None))
            if r["advisor_is_chair"]:
                self.assertIs(r["advisor_may_chair"], True)
            # Hanyang serves this page over http only.
            self.assertRegex(r["source"], r"^https://|^http://www\.sgs\.hanyang\.ac\.kr/")
        graph = dict(sources={}, programs=[], faculty=[], thesis_rules=rules)
        rows = {row[:3] for row in triples(graph)}
        for r in rows:
            self.assertNotIn(None, r)
        for r in rules:
            stated = {row[1] for row in rows if row[0] == r["id"]}
            self.assertEqual("advisorMayChair" in stated, r["advisor_may_chair"] is not None)

    def test_counseling_pages(self):
        import re
        from build_guide import ASK, OUT, RAW, build
        pages = build()
        self.assertEqual(set(pages), {p.relative_to(OUT).as_posix() for p in OUT.glob("*/*.md")})
        for name, text in pages.items():
            self.assertEqual(text, (OUT / name).read_text(encoding="utf8"), name)
            self.assertLess(len(text.encode("utf8")), 60000, name)
            for target in re.findall(re.escape(RAW) + r"guide/([^>)]+)", text):
                self.assertIn(target, pages)
            if name.endswith("-1.md"):
                # Stage 1 must not reveal anyone beyond the professor.
                self.assertIn(ASK, text)
                self.assertIn(name.replace("-1.md", "-2.md"), text)
                self.assertNotRegex(text.replace(ASK, ""), "지도교수|공동연구자|박사 이력|함께 배운")
        listed = {t["school"] for f in ("statistics", "sociology") for t in read(f, "basic")["faculty"]
                  if not t.get("period")}
        titles = {text.split(" · ")[0][2:] for name, text in pages.items() if name.endswith("-1.md")}
        self.assertLessEqual(listed, titles)

    def test_counseling_entry_points(self):
        root = ROOT.parent
        guide = (root / "AGENTS.md").read_text(encoding="utf8")
        self.assertLess(guide.index("## 1단계"), guide.index("## 2단계"))
        self.assertIn("답을 기다린다", guide)
        for name in ("CLAUDE.md", "GEMINI.md"):
            self.assertEqual((root / name).read_text(encoding="utf8"), "@AGENTS.md\n")
        for name in ("README.md", "llms.txt"):
            self.assertIn("/main/AGENTS.md", (root / name).read_text(encoding="utf8"))

    def test_offerings(self):
        for field in ("statistics", "sociology"):
            basic, expanded = read(field, "basic"), read(field, "expanded")
            self.assertEqual(basic["offerings"], expanded["offerings"])
            faculty = {t["id"]: t for t in basic["faculty"]}
            programs = {p["id"]: p for p in basic["programs"]}
            keys = set()
            for o in basic["offerings"]:
                key = (o["school"], o["level"], o["title"], tuple(sorted(o["instructors"])))
                self.assertNotIn(key, keys)
                keys.add(key)
                self.assertTrue(o["title"] and o["instructors"] and o["sources"])
                self.assertIn(o["level"], {"대학원", "학부", "미확인"})
                for term in o["terms"]:
                    self.assertRegex(term, r"^20\d\d-(1|2|여름|겨울)$")
                for uid in o["faculty"]:
                    self.assertEqual(faculty[uid]["school"], o["school"])
                for pid in o["programs"]:
                    self.assertEqual(programs[pid]["institution"], o["school"])
                    self.assertEqual("대학원" in programs[pid]["kind"], o["level"] == "대학원")
                for url in o["sources"]:
                    self.assertRegex(url, "^https?://")

    def test_offering_without_term_makes_no_term_edge(self):
        from triples import triples
        o = dict(school="A대", level="대학원", title="통계", instructors=["가"], faculty=[], programs=[],
                 terms=[], sources=["https://a.example"])
        graph = dict(sources={}, programs=[], faculty=[], offerings=[o])
        self.assertEqual([(row[1], row[2].rpartition("|")[2]) for row in triples(graph)], [("taughtBy", "가")])

    def test_design_record(self):
        from triples import SCHEMA
        text = (ROOT.parent / "DESIGN.md").read_text(encoding="utf8")
        for relation in ("hasAdvisor", "sharesAdvisor", "doctoralPeriodOverlaps", "hasCommitteeMember",
                         "likelyAdvisor", "hasThesisRule", "advisorOnCommittee", "advisorMayChair", "advisorIsChair", "minCommitteeSize",
                         "taughtBy", "openedIn", "openFor"):
            self.assertIn(relation, SCHEMA)
            self.assertIn(relation, text)
        from build_guide import rules_page
        self.assertEqual(rules_page(), (ROOT.parent / "THESIS_RULES.md").read_text(encoding="utf8"))

    def test_triples(self):
        import csv
        import io
        from triples import SCHEMA, clean, table, triples
        for field in ("statistics", "sociology"):
            basic, expanded = read(field, "basic"), read(field, "expanded")
            small, large = ({clean(row) for row in triples(g)} for g in (basic, expanded))
            self.assertLess(small, large)
            self.assertLessEqual({r for _, r, _ in large}, set(SCHEMA))
            text = table(basic, expanded)
            self.assertEqual(text, (ROOT / field / "triples.csv").read_text(encoding="utf8"))
            records = list(csv.DictReader(io.StringIO(text)))
            self.assertEqual(len(records), len(large))
            for row in records:
                self.assertTrue(row["head"] and row["tail"])
                self.assertRegex(row["근거"], "^https?://")
                self.assertEqual(row["방식"] == "추론", row["relation"] in ("sharesAdvisor", "likelyAdvisor"))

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

    def test_links_hold_no_staff_numbers(self):
        """Check every published text file, not only the graphs. Commit metadata needs a separate check."""
        import re
        root = ROOT.parent
        numbered = re.compile(r"[?&;](?:empNo|emp_no|emplNo|empl_no|eno|p_no|professorCode)=\d+(?![\w%])"
                              r"|mju\.ac\.kr/profsrIntrcn/\w+/\d+/\d+|cju\.ac\.kr/profl/\w+/\d+/\d+")
        mail = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")
        files = [p for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts
                 and p.suffix in {".json", ".csv", ".md", ".txt", ".py", ".yml"}]
        self.assertGreater(len(files), 300)
        for path in files:
            text = path.read_text(encoding="utf8")
            self.assertIsNone(numbered.search(text), path.name)
            self.assertEqual([m for m in mail.findall(text) if not m.endswith("users.noreply.github.com")], [], path.name)
        self.assertTrue(numbered.search("https://a.example/view.do?mode=view&empNo=" + "1" * 8))
        self.assertFalse(numbered.search("https://a.example/faculty.do"))

    def test_each_listed_teacher_makes_one_edge(self):
        import collections
        from triples import offering_id, triples
        for field in ("statistics", "sociology"):
            graph = read(field, "basic")
            edges = collections.Counter(row[0] for row in triples(graph) if row[1] == "taughtBy")
            wrong = [offering_id(o) for o in graph["offerings"] if edges[offering_id(o)] != len(o["instructors"])]
            self.assertEqual(wrong, [])

    def test_teacher_edges(self):
        from triples import triples
        person = dict(id="f|A대|김가나", school="A대", name="김가나", research="", source="https://a.example")

        def taught(title, instructors, faculty):
            o = dict(school="A대", level="대학원", title=title, instructors=instructors, faculty=faculty, programs=[],
                     terms=[], sources=["https://a.example"])
            graph = dict(sources={}, programs=[], faculty=[person], offerings=[o])
            return [row[2] for row in triples(graph) if row[1] == "taughtBy"]
        # Spelled differently, partly linked, and not linked at all.
        self.assertEqual(taught("통계", ["Gana Kim"], [person["id"]]), [person["id"]])
        both = taught("통계", ["김가나", "이다라"], [person["id"]])
        self.assertEqual((len(both), both[0]), (2, person["id"]))
        self.assertTrue(both[1].endswith("|이다라"))
        self.assertNotEqual(taught("통계", ["이다라"], []), taught("확률", ["이다라"], []))

    def test_coauthors_are_people_listed_once(self):
        import re
        from build_guide import spelling
        group = re.compile(r"associat|universit|institut|society|consorti|committee|investigator|on behalf|academy|council"
                           r"|\bgroup|학회|대학교|연구소", re.I)
        for field in ("statistics", "sociology"):
            for uid, works in read(field, "expanded")["network"].items():
                for work in works:
                    names = [name for name, _ in work["coauthors"]]
                    self.assertEqual(len({spelling(n) for n in names}), len(names), (uid, work["title"]))
                    for name in names:
                        self.assertIsNone(group.search(name), name)
                        self.assertNotRegex(name, r"^[A-Z]{4,}$")

    def test_guide_counts_papers_not_mentions(self):
        from build_guide import stage2
        work = dict(title="논문", doi="https://doi.org/10.1/a", source="https://doi.org/10.1/a",
                    coauthors=[["Julie M. Bugg", []], ["Julie M Bugg", []]])
        t = dict(id="f|A대|가", school="A대", name="가", research="통계")
        graph = dict(faculty=[t], papers=[], experience={}, neighbor_profiles={}, peers={}, lineage={}, chair_peers={},
                     network={t["id"]: [work]}, cv={})
        text = stage2(graph, "statistics", "A대", "0", [t], {"A대": "0"})
        self.assertIn("함께 쓴 논문 1편", text)
        self.assertEqual(text.count("- 공동연구자:"), 1)

    def test_undated_courses_are_not_called_timetable_courses(self):
        import re
        from build_guide import LINKS, proofs, stage1
        for path in (ROOT.parent / "guide").glob("*/*-1.md"):
            for line in path.read_text(encoding="utf8").splitlines():
                if line.startswith("시간표에서 확인한 수업"):
                    self.assertNotIn("학기 미확인", line, path.name)
                    self.assertIn("출처1", line)
                if line.startswith("담당 과목으로만 적힌 수업"):
                    self.assertNotRegex(re.sub(r"<[^>]*>", "", line), r"20\d\d-[12]")
        course = lambda i, terms: dict(school="A대", level="대학원", title=f"과목{i}", instructors=["가"], faculty=[],
                                       programs=["0-1"], terms=terms, sources=[f"https://a.example/{i}"])
        many = [course(i, ["2026-1"]) for i in range(LINKS + 2)]
        text = proofs(many, 30, "statistics")
        self.assertIn("외 2개", text)
        self.assertIn("graphs/statistics/courses.json", text)
        # A course that is not printed must not lend its source.
        self.assertNotIn(f"/{LINKS + 1}>", proofs(many, 3, "statistics"))
        program = dict(id="0-1", institution="A대", kind="대학원", major="통계", degree="석사", group="중심", ref=1, curriculum=[])
        graph = dict(programs=[program], offerings=[course(1, ["2026-1"]), course(2, [])], sources={"1": "https://a.example"},
                     catalog_date="", profile_date="")
        dated, stated = [next(x for x in stage1(graph, "statistics", "A대", "0", []).splitlines() if x.startswith(s))
                         for s in ("시간표에서", "담당 과목으로만")]
        self.assertTrue("과목1" in dated and "과목2" not in dated)
        self.assertTrue("과목2" in stated and "과목1" not in stated)

    def test_roster_shows_scope(self):
        import re
        from build_guide import flat
        for field in ("statistics", "sociology"):
            text = "\n".join(p.read_text(encoding="utf8") for p in (ROOT.parent / "guide" / field).glob("faculty*.md"))
            rows = {}
            for line in text.splitlines():
                if line.startswith("- ["):
                    rows[line[3:line.index("]")]] = line
            count = 0
            for t in read(field, "basic")["faculty"]:
                if t.get("scope") and not t.get("period") and t["research"].strip():
                    self.assertRegex(rows[t["school"]], re.escape(t["name"]) + r"\([^;]*\["
                                     + re.escape(flat(t["scope"])))
                    count += 1
            self.assertGreater(count, 50)

    def test_packet_courses_have_their_program(self):
        for field in ("statistics", "sociology"):
            graph = read(field, "basic")
            related = {p["id"] for p in graph["programs"] if p["group"] == "관련 후보"}
            hidden = 0
            for school in {o["school"] for o in graph["offerings"]}:
                result = packet(graph, school, "", "")
                listed = {p["id"] for p in result["programs"]}
                self.assertFalse(listed & related)
                for o in result["offerings"]:
                    self.assertLessEqual(set(o["programs"]), listed)
                everything = packet(graph, school, "", "", adjacent=True)["offerings"]
                self.assertGreaterEqual(len(everything), len(result["offerings"]))
                hidden += len(everything) - len(result["offerings"])
            self.assertGreater(hidden, 0)

    def test_stated_advisor_replaces_estimate(self):
        graph = read("sociology", "expanded")
        uid = "sociology|포항공과대학교|서지현"
        e = graph["experience"][uid]
        self.assertEqual((e["advisors"], e["postdoc_mentors"]), (["Richard A. Abrams"], ["Julie M. Bugg"]))
        self.assertNotIn("likely_advisors", e)
        shared = [w for w in graph["network"][uid] if "Richard A. Abrams" in {n for n, _ in w["coauthors"]}]
        self.assertGreaterEqual(len(shared), 4)

    def test_likely_advisor_rule(self):
        from likely_advisor import estimate
        n = lambda **k: {name: [f"{name}{i}" for i in range(c)] for name, c in k.items()}
        barred = dict(advisor_may_chair=False, advisor_is_chair=None)
        always = dict(advisor_may_chair=True, advisor_is_chair=True)
        cases = [(n(A=2), None, None, None), (n(A=3), None, None, "A"), (n(A=3, B=3), None, None, None),
                 (n(A=4, B=2), None, None, None), (n(A=5, B=2), None, None, "A"), (n(A=4, B=2), "A", None, "A"),
                 (n(A=9, B=1), "B", None, None), (n(A=9, B=3), "A", barred, "B"), (n(A=9, B=2), "A", barred, None),
                 (n(A=9), None, barred, None), (n(A=9), None, always, None), (n(A=3, B=1), "A", always, "A"),
                 (n(A=9, B=1), "B", always, None), ({}, None, None, None)]
        for papers, chair, rule, expected in cases:
            self.assertEqual(estimate(papers, chair, rule)[0], expected, (papers, chair, rule))
        # The same paper listed twice counts once. A rule from another period is not passed in, so the chair stands.
        self.assertIsNone(estimate({"A": ["x", "x", "y"]})[0])
        self.assertEqual(estimate(n(A=9, B=3), "A", None)[0], "A")

    def test_documented_numbers(self):
        import re
        text = (ROOT.parent / "DATA.md").read_text(encoding="utf8")
        present = []
        for field, label in (("statistics", "통계"), ("sociology", "사회학")):
            g = read(field, "expanded")
            row = next(x for x in text.splitlines() if re.match(rf"\| {label} \| [\d,]+ \| [\d,]+ \|", x))
            graduate = [p for p in g["programs"] if "대학원" in p["kind"]]
            self.assertEqual([int(x.replace(",", "")) for x in row.split("|")[2:-1]], [
                len(g["programs"]), len(graduate), sum(p["group"] != "관련 후보" for p in graduate),
                sum(len(p["curriculum"]) for p in g["programs"]), len(g["faculty"]),
                sum(bool(t["research"].strip()) for t in g["faculty"]),
                sum(bool(e["doctorate"][0]) for e in g["experience"].values()), len(g["papers"])])
            current = {t["id"] for t in g["faculty"] if not t.get("period")}
            taught = {uid for o in g["offerings"] for uid in o["faculty"]}
            present.append(f"{label} {len(current):,}명 중 {len(current & taught):,}명")
        self.assertIn(", ".join(present), text)

    def test_counseling_question_depends_on_the_student(self):
        for name in ("statistics", "sociology"):
            for path in (ROOT.parent / "guide" / name).glob("*-1.md"):
                text = path.read_text(encoding="utf8")
                for phrase in ("되묻지 않고", "다시 묻지 않는다", "아직 말하지 않았다면"):
                    self.assertIn(phrase, text)
        self.assertIn("억지로 채우지 않는다", (ROOT.parent / "AGENTS.md").read_text(encoding="utf8"))

    def test_front_page(self):
        """The README numbers come from the graphs, and every file it offers exists."""
        import re
        root = ROOT.parent
        text = (root / "README.md").read_text(encoding="utf8")
        graphs = [read(f, "expanded") for f in ("statistics", "sociology")]
        for label, count in (
                ("공시된 학과·전공 과정", lambda g: len(g["programs"])),
                ("교수 기록", lambda g: len(g["faculty"])),
                ("담당 교수가 적힌 강좌", lambda g: len(g["offerings"])),
                ("박사 지도교수를 확인한 교수", lambda g: sum(bool(e.get("advisors")) for e in g["experience"].values())),
                ("같은 스승에게 배운 교수 쌍", lambda g: len({frozenset((uid, p["faculty_id"]))
                                                   for uid, people in g["lineage"].items() for p in people})),
                ("교수와 공동논문의 연결", lambda g: sum(map(len, g["network"].values())))):
            self.assertIn("| " + " | ".join([label] + [f"{count(g):,}" for g in graphs]) + " |", text)
        for target in re.findall(r"\]\((?!https?:|#)([^)#]+)", text):
            self.assertTrue((root / target).exists(), target)
        for field in ("statistics", "sociology"):
            for name in ("basic.json", "expanded.json", "courses.json", "triples.csv"):
                self.assertIn(f"graphs/{field}/{name}", text)
        # The example on the front page must stay true.
        taught = {(o["title"], tuple(o["instructors"])): o["terms"] for o in graphs[0]["offerings"]
                  if o["school"] == "서울대학교" and o["level"] == "대학원"}
        self.assertIn("2026-1", taught["통계적 기계학습", ("김지수",)])
        self.assertIn("2027-1", taught["통계적 기계학습", ("김용대",)])
