"""같은 자료에서 기본형과 확장형의 결과를 비교한다."""
from statkg import Graph, load


def run(data, links):
    base = Graph(data, [])
    extended = Graph(data, links)
    queries = sorted({e["t"] for e in data["edges"] if e["r"] == "연구분야"})
    findings = {}
    for field in queries:
        a = base.compare(field)
        b = extended.compare(field, expanded=True)
        if a != [dict(row, clues=[]) for row in b]:
            raise ValueError(f"{field}에서 직접 후보나 강의가 달라짐")
        paths = {(row["id"], clue["id"], topic)
                 for row in b for clue in row["clues"] for topic in clue["topics"]}
        findings[field] = (len(a), len({r["unit"] for r in a}), sorted(paths))
    return findings


def report():
    data, links, version = load()
    rows = run(data, links)
    n_extra = sum(bool(paths) for _, _, paths in rows.values())
    researchers = {p for edge in links for p in [edge["from"], edge["to"]]}
    print(f"자료 {version} · 공저 {len(links)}쌍 · 관련 교수 ID {len(researchers)}개")
    print(f"연구분야 {len(rows)}개에서 기본 후보·강의 동일")
    print(f"이웃 분야가 추가된 검색 {n_extra}개 · 추가 단서 없는 검색 {len(rows)-n_extra}개")
    graph = Graph(data, links)
    backed = [field for field in rows if any(r["clues"] for r in
              graph.compare(field, expanded=True, paper_only=True))]
    print("논문에서 두 주제를 확인한 검색", len(backed), "개", ", ".join(backed))
    print("공저 자료가 있는 사례를 골라 넣었으므로 추천 정확도를 뜻하지 않는다.")
    for topic in ["생존분석", "베이즈통계", "인과추론", "비모수통계", "다단계지식그래프추론"]:
        if topic not in rows:
            continue
        count, schools, paths = rows[topic]
        print(f"\n{topic} · 후보 {count}명 · 학과 {schools}곳 · 추가 경로 {len(paths)}개")
        for who, neighbor, field in paths:
            print(f"  {who} → {neighbor} → {field}")


if __name__ == "__main__":
    report()
