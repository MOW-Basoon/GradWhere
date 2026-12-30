"""Measure what the expanded graph adds without changing the student query."""
from gradwhere import ROOT, packet, read


def measure(field):
    basic, expanded = (read(field, v) for v in ("basic", "expanded"))
    queries = {(p["school"], p["research"]) for p in basic["faculty"]
               if not p.get("period") and p["research"].strip()}
    added = neighbors = without_courses = 0
    for school, topic in sorted(queries):
        # The empty course filter retains every listed graduate course in scope.
        a = packet(basic, school, topic, "")
        b = packet(expanded, school, topic, "")
        if any(b.get(k) != v for k, v in a.items()) or not a["faculty"]:
            raise ValueError(f"공통 근거 확인 필요 — {field}, {school}, {topic}")
        added += bool(b["experience"] or b["papers"] or b["network"])
        neighbors += bool(b["neighbors"] or b["network"] or any(
            e.get("advisors") or e.get("postdoc_mentors") or e.get("committee_chairs")
            for e in b["experience"].values()))
        without_courses += not any(p["curriculum"] for p in a["programs"])
    return len(queries), added, neighbors, without_courses


if __name__ == "__main__":
    print("분야 | 검색 조합 | 추가 근거 | 직접 연결된 사람 | 교과 결과 없음")
    for folder in sorted(ROOT.iterdir()):
        if folder.is_dir() and (folder / "basic.json").is_file():
            print(folder.name, *measure(folder.name), sep=" | ")
