"""Export each graph as (head, relation, tail) rows. Python 3.10+.

A missing row means unknown, never false. Observed and derived facts use different relations.
"""
import collections
import csv
import io

from gradwhere import ROOT, read

# relation: (meaning, observed or derived)
SCHEMA = {
    "offeredBy": ("과정을 운영하는 학교", "관측"),
    "hasCourse": ("과정의 교육과정에 있는 과목", "관측"),
    "affiliatedWith": ("교수 기록이 속한 학교", "관측"),
    "researches": ("공개된 연구 분야", "관측"),
    "taught": ("담당 이력이 있는 과목, 수준 미확인", "관측"),
    "taughtBy": ("시간표나 교수 소개에 적힌 강좌의 담당 교수", "관측"),
    "openedIn": ("시간표에 강좌가 있는 학기", "관측"),
    "openFor": ("강좌를 연 과정", "관측"),
    "memberOfLab": ("연결된 연구실", "관측"),
    "hasDoctorate": ("박사 이력", "관측"),
    "hasAdvisor": ("박사 지도교수", "관측"),
    "hasPostdocMentor": ("박사후 멘토", "관측"),
    "hasCommitteeChair": ("학위논문위원장", "관측"),
    "hasCommitteeMember": ("박사논문 심사위원", "관측"),
    "workedAt": ("경력 기관", "관측"),
    "authored": ("논문의 저자", "관측"),
    "doctoralPeriodOverlaps": ("지도교수가 같고 박사과정 기간도 겹침", "관측"),
    "sharesCommitteeChair": ("같은 시점에 논문위원장이 같음", "관측"),
    "likelyAdvisor": ("심사위원이면서 박사과정 무렵 함께 논문을 쓴 사람. 지도교수로 추정", "추론"),
    "hasThesisRule": ("박사논문 심사 규정", "관측"),
    "minCommitteeSize": ("최소 심사위원 수", "관측"),
    "advisorOnCommittee": ("지도교수의 심사위원 포함 여부", "관측"),
    "advisorMayChair": ("지도교수가 심사위원장을 맡을 수 있는지", "관측"),
    "advisorIsChair": ("지도교수가 심사위원장을 맡도록 정함", "관측"),
    "sharesAdvisor": ("hasAdvisor 두 개를 이어 얻은 같은 스승의 제자", "추론"),
}


def shared_advisors(experience):
    """Two hops: x hasAdvisor a, y hasAdvisor a. Study dates are not needed."""
    students = collections.defaultdict(set)
    for uid, record in experience.items():
        for advisor in record.get("advisors", []):
            students[advisor].add(uid)
    return {(x, advisor, y) for advisor, group in students.items() for x in group for y in group if x != y}


def offering_id(o):
    """A course is identified by school, level, title and instructors, not by title alone."""
    return "|".join(("강좌", o["school"], o["level"], o["title"], ", ".join(o["instructors"])))


def spellings(uid, record):
    """Every way one professor's name is written in the faculty record."""
    names = {uid.split("|", 2)[2], record.get("name", ""), record.get("name_ko", "")}
    names |= {part for name in names for part in name.replace(")", "").split("(")}
    return {"".join(name.split()).casefold() for name in names} - {""}


def unmatched(o, known):
    """Listed teachers who are not one of the linked professors.

    A course sheet may spell a linked professor differently, so equal counts mean everyone is linked.
    """
    if len(o["instructors"]) <= len(o["faculty"]):
        return []
    linked = {name for uid in o["faculty"] for name in spellings(uid, known.get(uid, {}))}
    return [name for name in o["instructors"] if "".join(name.split()).casefold() not in linked]


def teacher_id(o, name):
    """A name alone does not identify a person, so an unlinked teacher belongs to one course only."""
    return offering_id(o).replace("강좌", "담당자", 1) + "|" + name


def triples(graph):
    """Yield (head, relation, tail, evidence)."""
    links = graph["sources"]
    for p in graph["programs"]:
        yield p["id"], "offeredBy", p["institution"], links[str(p["ref"])]
        for course in p["curriculum"]:
            yield p["id"], "hasCourse", course["title"], links[str(course["ref"])]
    for t in graph["faculty"]:
        uid, source = t["id"], t["source"]
        yield uid, "affiliatedWith", t["school"], source
        if t["research"].strip():
            yield uid, "researches", t["research"], source
        if t.get("taught_unspecified_level"):
            yield uid, "taught", t["taught_unspecified_level"], source
        if t.get("lab"):
            yield uid, "memberOfLab", t["lab"][0], t["lab"][1]
    known = {t["id"]: t for t in graph["faculty"]}
    for o in graph.get("offerings", []):
        node, proof = offering_id(o), " ".join(o["sources"])
        for uid in o["faculty"]:
            yield node, "taughtBy", uid, proof
        for name in unmatched(o, known):
            yield node, "taughtBy", teacher_id(o, name), proof
        for term in o["terms"]:
            yield node, "openedIn", term, proof
        for program in o["programs"]:
            yield node, "openFor", program, proof
    for uid, e in graph.get("experience", {}).items():
        degree = e.get("doctorate", ("", ""))
        if degree[0]:
            yield uid, "hasDoctorate", *degree
        profiles = {(n["relation"], n["name"]): n["relation_source"]
                    for n in graph["neighbor_profiles"].get(uid, [])}
        for key, relation, source in (("advisors", "hasAdvisor", "advisor_source"),
                                      ("postdoc_mentors", "hasPostdocMentor", "postdoc_source"),
                                      ("committee_chairs", "hasCommitteeChair", "committee_source")):
            for name in e.get(key, []):
                proof = e.get("advisor_evidence", {}).get(name, [""])[0] if key == "advisors" else ""
                yield uid, relation, name, proof or e.get(source) or profiles.get((key, name)) or degree[1]
        for name, source in e.get("committee_members", []):
            yield uid, "hasCommitteeMember", name, source
        for guess in e.get("likely_advisors", []):
            yield uid, "likelyAdvisor", guess["name"], " ".join(guess["sources"])
        for place, _, source in e.get("appointments", []):
            yield uid, "workedAt", place, source
    for rule in graph.get("thesis_rules", []):
        yield rule["school"], "hasThesisRule", rule["id"], rule["source"]
        for key, relation in (("min_members", "minCommitteeSize"), ("advisor_included", "advisorOnCommittee"),
                              ("advisor_may_chair", "advisorMayChair"),
                              ("advisor_is_chair", "advisorIsChair")):
            if rule[key] is not None:
                value = {True: "예", False: "아니요"}.get(rule[key]) if isinstance(rule[key], bool) else str(rule[key])
                yield rule["id"], relation, value, rule["source"]
    for paper in graph.get("papers", []):
        for uid in paper["authors"]:
            yield uid, "authored", paper["title_or_doi"], paper["source"]
    for uid, works in graph.get("network", {}).items():
        for work in works:
            paper = work.get("doi") or work["title"]
            yield uid, "authored", paper, work["source"]
            for name, _ in work["coauthors"]:
                yield name, "authored", paper, work["source"]
    for key, relation in (("peers", "doctoralPeriodOverlaps"), ("chair_peers", "sharesCommitteeChair")):
        for uid, people in graph.get(key, {}).items():
            for p in people:
                yield uid, relation, p.get("faculty_id", p["name"]), " ".join(p["sources"])
    for uid, people in graph.get("lineage", {}).items():
        for p in people:
            yield uid, "sharesAdvisor", p["faculty_id"], " ".join(p["sources"])


def clean(row):
    """Collapse line breaks and repeated spaces so one name stays one node."""
    return tuple(" ".join(value.split()) for value in row[:3])


def table(basic, expanded):
    """One row per triple. The basic graph is a subset of the expanded one."""
    from faculty_coverage import safe_cell
    known = {clean(row) for row in triples(basic)}
    merged = {}
    for row in triples(expanded):
        merged.setdefault(clean(row), row[3])
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["head", "relation", "tail", "방식", "기본형 포함", "근거"])
    for key in sorted(merged):
        writer.writerow(safe_cell(x) for x in (
            *key, SCHEMA[key[1]][1], "예" if key in known else "아니요", merged[key]))
    return output.getvalue()


if __name__ == "__main__":
    for field in ("statistics", "sociology"):
        text = table(read(field, "basic"), read(field, "expanded"))
        (ROOT / field / "triples.csv").write_bytes(text.encode("utf8"))
        rows = list(csv.reader(io.StringIO(text)))[1:]
        print(field, len(rows), dict(collections.Counter(row[1] for row in rows)))
