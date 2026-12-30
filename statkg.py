"""통계학과 대학원 비교. Python 3.10 이상, 외부 패키지 불필요."""
import argparse
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=4096)
def norm(text):
    return re.sub(r"[^0-9a-z가-힣]", "", unicodedata.normalize("NFKC", text).lower())


def load():
    raw = (ROOT / "StatKG.json").read_bytes()
    extra = (ROOT / "links.json").read_bytes()
    version = hashlib.sha256(raw + b"\n" + extra).hexdigest()[:12]
    return json.loads(raw), json.loads(extra), version


class Graph:
    def __init__(self, data, links):
        self.people = data["people"]
        self.sources = data["sources"]
        self.facts = defaultdict(list)
        self.units = {}
        self.fields = defaultdict(dict)
        self.courses = defaultdict(list)
        self.neighbors = defaultdict(list)
        for e in data["edges"]:
            pid = e["h"]
            if pid not in self.people or e["source"] not in self.sources:
                raise ValueError("교수 ID 또는 출처 누락")
            self.facts[pid].append(e)
            if e["r"] == "소속":
                if pid in self.units:
                    raise ValueError("소속 중복 확인 필요")
                self.units[pid] = e["t"]
            elif e["r"] == "연구분야":
                self.fields[pid][e["t"]] = e["source"]
        if self.units.keys() != self.people.keys():
            raise ValueError("소속 누락")
        for e in data["edges"]:
            if e["r"] == "담당과목":
                self.courses[self.units[e["h"]]].append(e)
        self.topics = {norm(t): t for row in self.fields.values() for t in row}
        for t, words in data["aliases"].items():
            if norm(t) in self.topics:
                for w in words:
                    self.topics.setdefault(norm(w), self.topics[norm(t)])
        for link in links:
            a, b, r = link["from"], link["to"], link["relation"]
            if a == b or a not in self.people or b not in self.people:
                raise ValueError("연결된 교수 ID 확인 필요")
            if not link.get("source") or not link.get("evidence") or not link.get("year"):
                raise ValueError("연결에 근거와 연도 필요")
            if r not in ("공저", "공동과제", "지도받음"):
                raise ValueError("관계 유형 확인 필요")
            self.neighbors[a].append((b, link))
            if r != "지도받음":
                self.neighbors[b].append((a, link))

    def compare(self, field, course="", term="", expanded=False, paper_only=False):
        """연구 후보와 같은 학과 강의를 반환한다. 이웃은 추가 탐색 단서로만 쓴다."""
        topic = self.topics.get(norm(field))
        rows = []
        for pid, person in self.people.items():
            if person["status"] == "명예교수" or topic not in self.fields[pid]:
                continue
            unit = self.units[pid]
            classes = [e for e in self.courses.get(unit, ())
                       if (not term or term == e["term"]) and norm(course) in norm(e["t"])]
            clues = []
            if expanded:
                for neighbor, link in self.neighbors.get(pid, ()):
                    other = self.fields[neighbor]
                    new = {t: other[t] for t in other if t not in self.fields[pid]}
                    # 논문 단위 검토를 거친 주제 두 개가 함께 확인되는 경우만 강조한다.
                    checked = set(link.get("paper_topics", []))
                    supported = sorted(t for t in new if t in checked and topic in checked)
                    if paper_only:
                        new = {t: new[t] for t in supported}
                    if new:
                        clues.append({"id": neighbor, "link": link, "topics": new,
                                      "supported": supported})
            rows.append({"id": pid, "unit": unit, "topic": topic,
                         "source": self.fields[pid][topic], "courses": classes, "clues": clues})
        return rows

    def show_pair(self, field, course="", term="", paper_only=False):
        base = self.compare(field, course, term)
        extra = self.compare(field, course, term, expanded=True, paper_only=paper_only)
        print("A · 연구분야와 같은 학과 수업")
        if not base:
            print("표본에 일치하는 연구분야가 없습니다. 분야명이나 등록된 별칭으로 검색하세요.")
            return
        for row in base:
            print(row["unit"], row["id"], row["topic"], self.sources[row["source"]]["url"])
            if not row["courses"]:
                print("  해당 강의 자료 미확인")
            for e in row["courses"]:
                print(" ", e["term"], e["t"], e["h"], self.sources[e["source"]]["url"])
        print("\nB · A의 결과에 추가되는 이웃 단서")
        if not any(row["clues"] for row in extra):
            print("조건을 충족하는 추가 단서 없음")
        for row in extra:
            for clue in row["clues"]:
                link = clue["link"]
                print(row["id"], link["relation"], clue["id"], link["year"], link["source"])
                print(link["evidence"])
                for t, src in clue["topics"].items():
                    label = "공동논문에서 두 주제 확인" if t in clue["supported"] else "이웃 프로필 단서 · 주제 연결 미확인"
                    print(" ", label, t, self.sources[src]["url"])
        print("연구 주제는 지도 가능성, 수업 기록은 대학원 수강 자격과 별도로 확인하세요.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--field", default="다단계지식그래프추론")
    parser.add_argument("--course", default="통계계산")
    parser.add_argument("--term", default="")
    parser.add_argument("--paper-only", action="store_true", help="공동논문에서 두 주제를 직접 확인한 단서만 표시")
    args = parser.parse_args()
    data, links, version = load()
    print("자료 버전", version)
    Graph(data, links).show_pair(args.field, args.course, args.term, args.paper_only)
