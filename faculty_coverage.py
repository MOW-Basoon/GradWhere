"""Export the public evidence index from an expanded graph. Python 3.10+."""
import csv
import io

from gradwhere import ROOT, read


COLUMNS = (
    "교수 ID", "학교", "이름", "범위 제한", "시점 제한", "연구 분야", "명단 근거",
    "개인 홈페이지", "CV", "연구실", "연구실 근거", "연구실 홈페이지",
    "박사 이력", "학위 근거", "박사 지도교수", "지도 근거", "논문위원장", "위원장 근거",
    "공저 논문 수", "공저자 표기 수", "같은 시기 지도 동료 수", "동시기 위원장 공통 인원",
    "자료 내 동일 지도교수 연결 수", "누락 항목",
)


def safe_cell(value):
    value = str(value)
    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def rows(graph):
    for t in sorted(graph["faculty"], key=lambda x: x["id"]):
        uid = t["id"]
        exp = graph["experience"].get(uid, {})
        degree, source = exp.get("doctorate", ("", ""))
        lab, evidence, site = t.get("lab", ("", "", ""))
        cv = graph["cv"].get(uid, "")
        works = graph["network"].get(uid, [])
        authors = {name.casefold().strip() for work in works for name, _ in work["coauthors"]}
        peers = graph["peers"].get(uid, [])
        chairs = graph["chair_peers"].get(uid, [])
        supervisors = exp.get("advisors", [])
        committee = exp.get("committee_chairs", [])
        missing = [label for label, value in (
            ("연구 분야", t["research"]), ("CV", cv), ("연구실", lab), ("연구실 홈페이지", site),
            ("학위", degree), ("박사 지도", supervisors), ("외부 포함 공저 목록", works),
            ("같은 시기 지도 동료", peers)) if not value]
        yield (
            uid, t["school"], t["name"], t.get("scope", ""), t.get("period", ""),
            t["research"], t["source"], t.get("website", ""), cv, lab, evidence, site,
            degree, source, " / ".join(supervisors),
            " ".join(dict.fromkeys(exp.get("advisor_evidence", {}).get(name, [exp.get("advisor_source", source)])[0]
                                   for name in supervisors)),
            " / ".join(committee), exp.get("committee_source", source) if committee else "",
            len(works), len(authors), len(peers), len(chairs), len(graph["lineage"].get(uid, [])),
            " / ".join(missing),
        )


def export(graph):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in rows(graph):
        writer.writerow(map(safe_cell, row))
    return output.getvalue()


def network_index(graph):
    """One row per professor and publication. Preserve author spellings as listed."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["교수 ID", "연도", "제목", "저자 표기", "공저자 표기", "DOI", "대조 기준", "추가 근거", "서지 근거"])
    for key, works in sorted(graph["network"].items()):
        for work in sorted(works, key=lambda x: (-int(x["year"]), x["title"])):
            writer.writerow(safe_cell(x) for x in (
                key, work["year"], work["title"], work.get("author", ""),
                " / ".join(a[0] for a in work["coauthors"]), work.get("doi", ""),
                work.get("basis", work["evidence"]), work.get("collaboration_source", work.get("anchor", "")),
                work["source"],
            ))
    return output.getvalue()


def training_index(graph):
    """Represent each pair once per relation. Do not infer introductions or friendship."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["관계", "교수 ID", "상대 교수 ID", "상대 이름", "공통 지도교수 또는 위원장",
                     "교수 기간", "상대 기간", "위원장 확인 연도", "상대 연구", "공동 활동",
                     "활동 근거", "기간 설명", "관계 근거"])
    for key, label in (("lineage", "같은 지도교수"),
                       ("peers", "박사과정 시기 중첩"),
                       ("chair_peers", "동시기 논문위원장 공통")):
        for uid, links in sorted(graph[key].items()):
            for link in links:
                other = link.get("faculty_id", "")
                if other and other < uid:
                    continue
                periods = ["–".join(map(str, dates)) for dates in link.get("periods", [[], []])]
                writer.writerow(safe_cell(x) for x in (
                    label, uid, other, link.get("name", other.rpartition("|")[2]),
                    link.get("advisor", link.get("chair")), *periods, link.get("evidence_year", ""),
                    link["research"], *link.get("activity", ["", ""]), link.get("note", ""),
                    " ".join(link["sources"]),
                ))
    return output.getvalue()


def school_index(graphs):
    lines = [
        "# 학교별 자료 확인 범위", "",
        "교수별 근거는 [통계학](graphs/statistics/evidence.csv)과 [사회학](graphs/sociology/evidence.csv)에서 확인할 수 있다.",
        "공저 논문과 저자 목록은 [통계학](graphs/statistics/publications.csv)과 [사회학](graphs/sociology/publications.csv)에,",
        "같은 지도교수와 논문위원장을 확인한 근거는 [통계학](graphs/statistics/training.csv)과 [사회학](graphs/sociology/training.csv)에 있다.", "",
        "동일인 여부가 불확실해 그래프에서 제외한 서지는 [통계학](graphs/statistics/review.csv)과 [사회학](graphs/sociology/review.csv)에서 따로 확인한다.", "",
        "공시 과정과 명단의 차이, 학위논문과 보직 자료의 적용 범위는 [대조 기록](DATA.md#과정과-교수-명단을-대조한-기준)에 정리했다.", "",
        "학교명은 공시 표기를 따른다. 대학원 과정과 교과는 관련 후보도 포함한다. 교수 명단만 있는 학교도 포함한다. 교수 기록이 있어도 학교 전체 명단이나 개별 과정 소속, 지도 권한까지 확인한 것은 아니다.",
        "기본 검색은 연구 분야가 있고 시점·범위 제한이 없는 교수 기록 수다. 내부 공동논문은 학교마다 한 번, 인물 연결은 출발 교수마다 한 번씩 센다.",
        "공통 지도교수는 자료 내 교수끼리의 연결이며 재학 시기와 무관하다. 지도 동료는 박사과정 시기까지 겹친 사람으로, 자료 밖의 연구자도 포함한다. 공통 위원장은 동일 시점의 학위논문위원장 기록이다. 0은 미확인을 뜻한다.", "",
    ]
    for graph in graphs:
        schools = {p["institution"] for p in graph["programs"]} | {t["school"] for t in graph["faculty"]}
        catalog = {p["institution"] for p in graph["programs"]}
        core = {p["institution"] for p in graph["programs"] if p["group"] != "관련 후보"}
        grad = {p["institution"] for p in graph["programs"]
                if p["group"] != "관련 후보" and "대학원" in p["kind"]}
        known = {t["school"] for t in graph["faculty"]}
        screened = {t["school"] for t in graph["faculty"]
                    if not t.get("scope") and not t.get("period") and t["research"].strip()}
        historical = known - {t["school"] for t in graph["faculty"] if not t.get("period")}
        lines.extend([
            "## " + {"statistics": "통계학", "sociology": "사회학"}[graph["field"]], "",
            f"중심 전공 학교 {len(core)}곳 중 {len(core & known)}곳에서 교수 기록을 확인했다. "
            f"대학원에 중심 전공이 있는 학교는 {len(grad)}곳이며 그중 {len(grad & known)}곳에 교수 기록이 있다. "
            f"관련 후보까지 포함한 공시 학교 {len(catalog)}곳 중 {len(catalog & known)}곳에 교수 기록이 있다. "
            f"교수 명단만 있는 학교까지 더하면 {len(schools)}곳 중 {len(known)}곳이다.", "",
            f"중심 대학원 중 연구 분야로 기본 검색에 나오는 학교는 {len(grad & screened)}곳이다.",
            "기본 검색에 나오지 않는 중심 대학원 소재 학교 · " + (", ".join(sorted(grad - screened)) or "없음"),
            "",
            "교수 기록이 모두 과거 시점으로 한정된 학교 · " + (", ".join(sorted(historical)) or "없음"),
            "",
            "| 학교 표기 | 분류 | 대학원 과정 | 대학원 교과 | 교수 기록 | 기본 검색 | 박사 이력 | 내부 공동논문 | "
            "연구 분야 | 연구실 | CV | 교수–논문 연결 | 지도·위원 프로필 | 지도 동료 | 공통 지도교수 | 공통 위원장 |",
            "|---|---|" + "---:|" * 14,
        ])
        for school in sorted(schools):
            programs = [p for p in graph["programs"] if p["institution"] == school and "대학원" in p["kind"]]
            faculty = [t for t in graph["faculty"] if t["school"] == school]
            ids = {p["id"] for p in faculty}
            category = "대학원 중심" if school in grad else "학부 중심" if school in core else "관련 후보" if school in catalog else "명단만 확인"
            row = [
                school, category, len(programs), sum(len(p["curriculum"]) for p in programs), len(faculty),
                sum(bool(t["research"].strip()) and not t.get("scope") and not t.get("period") for t in faculty),
                len(ids & graph["experience"].keys()),
                sum(bool(ids.intersection(p["authors"])) for p in graph["papers"]),
                sum(bool(t["research"].strip()) for t in faculty), sum("lab" in t for t in faculty),
                len(ids & graph["cv"].keys()),
                *(sum(len(graph[k].get(i, [])) for i in ids)
                  for k in ("network", "neighbor_profiles", "peers", "lineage", "chair_peers")),
            ]
            lines.append("| " + " | ".join(map(str, row)) + " |")
        missing = sorted({(p["institution"], p["major"]) for p in graph["programs"]
                          if p["institution"] not in known})
        if missing:
            lines.extend(["", "### 교수 명단을 확인하지 못한 학교와 전공", "",
                          "같은 학교의 같은 전공명은 한 번만 표시한다.", ""])
            lines.extend(f"- {school} · {major}" for school, major in missing)
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    graphs = [read(field, "expanded") for field in ("statistics", "sociology")]
    for graph in graphs:
        (ROOT / graph["field"] / "evidence.csv").write_bytes(export(graph).encode("utf8"))
        for filename, generate in (("training", training_index), ("publications", network_index)):
            (ROOT / graph["field"] / f"{filename}.csv").write_bytes(generate(graph).encode("utf8"))
    (ROOT.parent / "COVERAGE.md").write_bytes(school_index(graphs).encode("utf8"))
