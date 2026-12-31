"""Build two matched, portable evidence packets. Python 3.10+."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "graphs"


def read(field, variant):
    """Both variants share one course file, so their offerings can never differ."""
    graph, offerings = (json.loads((ROOT / field / f"{name}.json").read_text(encoding="utf8"))
                        for name in (variant, "courses"))
    return {**graph, "offerings": offerings}


def matches(text, term):
    return "".join(term.casefold().split()) in "".join(text.casefold().split())


def packet(graph, school, topic, course, adjacent=False):
    programs = []
    for row in graph["programs"]:
        if row["institution"] != school or "대학원" not in row["kind"]:
            continue
        if not adjacent and row["group"] == "관련 후보":
            continue
        selected = [c for c in row["curriculum"] if matches(c["title"], course)]
        programs.append({**row, "curriculum": selected, "catalog_size": len(row["curriculum"])})
    faculty = {t["id"]: t for t in graph["faculty"]}
    direct = [t for t in faculty.values()
              if not t.get("period") and (adjacent or not t.get("scope"))
              and t["school"] == school and matches(t["research"], topic)]
    result = {k: graph[k] for k in ("field", "guidance", "catalog_date", "profile_date", "sources")}
    result.update(question=dict(school=school, topic=topic, course=course),
                  programs=programs, faculty=direct)
    listed, chosen = {p["id"] for p in programs}, {t["id"] for t in direct}
    # Keep only courses whose program is in this packet or was never identified.
    result["offerings"] = [{**o, "programs": [p for p in o["programs"] if p in listed]}
                           for o in graph["offerings"] if o["school"] == school and o["level"] == "대학원"
                           and (not o["programs"] or listed.intersection(o["programs"]))
                           and (chosen.intersection(o["faculty"])
                                or matches(o["title"], course) and listed.intersection(o["programs"]))]
    if "experience" in graph:
        ids = {t["id"] for t in direct}
        edges = [p for p in graph["papers"] if ids.intersection(p["authors"])]
        neighbors = {uid for p in edges for uid in p["authors"]} - ids
        # Require a profile reference even for locally extended graphs.
        confirmed = {
            uid: [entry for entry in papers if entry["evidence"] in
                  ("profile_citation", "profile_doi")]
            for uid, papers in graph["network"].items() if uid in ids
        }
        result.update(lineage={uid: people for uid, people in graph["lineage"].items() if uid in ids},
                      chair_peers={uid: people for uid, people in graph["chair_peers"].items() if uid in ids},
                      peers={uid: people for uid, people in graph["peers"].items() if uid in ids},
                      neighbor_profiles={uid: people for uid, people in graph["neighbor_profiles"].items()
                                         if uid in ids},
                      network={k: items for k, items in confirmed.items() if items},
                      cv={uid: url for uid, url in graph["cv"].items() if uid in ids},
                      experience={uid: e for uid, e in graph["experience"].items() if uid in ids},
                      papers=edges, neighbors=[faculty[uid] for uid in sorted(neighbors)])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="같은 진학 질문을 두 그래프에 적용합니다.")
    parser.add_argument("field", choices=sorted(p.name for p in ROOT.iterdir() if p.is_dir()))
    parser.add_argument("school", help="학교명. 과정의 institution 값과 일치해야 합니다.")
    parser.add_argument("topic", help="연구 분야에서 찾을 문자열")
    parser.add_argument("course", help="교과목명에서 찾을 문자열")
    parser.add_argument("--adjacent", action="store_true", help="관련 후보 과정도 포함")
    parser.add_argument("--out", type=Path, required=True, help="새로 만들 결과 폴더")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    for version in ("basic", "expanded"):
        data = packet(read(args.field, version), args.school, args.topic, args.course, args.adjacent)
        (args.out / f"{version}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        print(version, "과정", len(data["programs"]), "일치 과목",
              sum(len(p["curriculum"]) for p in data["programs"]),
              "직접 후보", len(data["faculty"]), "같은 시기 지도 동료", sum(map(len, data.get("peers", {}).values())),
              "공통 지도교수 연결", sum(map(len, data.get("lineage", {}).values())),
              "공통 논문위원장 연결", sum(map(len, data.get("chair_peers", {}).values())),
              "내부 공저자", len(data.get("neighbors", [])),
              "지도·위원 프로필", sum(map(len, data.get("neighbor_profiles", {}).values())))
