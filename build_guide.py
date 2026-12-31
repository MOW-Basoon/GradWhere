"""Build small per-school pages that chat AIs can open one at a time. Python 3.10+.

Stage 1 pages hold research areas and graduate courses. Stage 2 pages hold the people
connected to each professor. They are separate files so that a counselor can stop and
ask the student before going further.
"""
import collections
from pathlib import Path

from gradwhere import ROOT, read

OUT = ROOT.parent / "guide"
RAW = "https://raw.githubusercontent.com/MOW-Basoon/GradWhere/main/"
FIELDS = {"statistics": "통계·데이터", "sociology": "사회학"}
ASK = ("지금까지는 지도 분야와 수업만 봤어요. 혹시 그 너머의 연결, 그러니까 이 교수님의 옛 지도교수, "
       "함께 배운 동료, 공동연구자까지 같이 고려해서 상담해 줄까요?")
COAUTHORS = 6
LINKS = 6  # Source links printed after one course list.
PAGE_BYTES = 55000  # Some chat AIs cut longer pages.


def flat(text):
    return " ".join(str(text).split()).replace("|", "/")


def short(text, size=60):
    """Keep whole phrases up to the size limit so that index pages stay small."""
    text = flat(text)
    if len(text) <= size:
        return text
    cut = text[:size].rpartition(",")[0] or text[:size].rpartition(" ")[0] or text[:size]
    return cut.rstrip(" ,;") + " 등"


def link(label, url):
    return f"[{label}](<{url}>)" if url else label


def spelling(name):
    """Compare names by letters only: Julie M Bugg, Julie M. Bugg."""
    return "".join(c for c in name.casefold() if c.isalnum())


def codes(graph, other):
    """Stable ASCII file codes: the school code at the start of each program ID."""
    found = {}
    for p in graph["programs"]:
        found.setdefault(p["institution"], set()).add(p["id"].split("-")[0])
    # Some schools have professors here but programs only in the other field.
    for school in {t["school"] for t in graph["faculty"]} - set(found):
        found[school] = {p["id"].split("-")[0] for p in other["programs"] if p["institution"] == school} or {
            "x" + school.encode("utf8").hex()[:12]}
    owners = collections.Counter(min(v) for v in found.values())
    result, seen = {}, collections.Counter()
    for school in sorted(found):
        code = min(found[school])
        seen[code] += 1
        result[school] = code if owners[code] == 1 else f"{code}-{seen[code]}"
    return result


def people(graph):
    """Current records only. Dated records are excluded from candidate search."""
    rows = collections.defaultdict(list)
    for t in graph["faculty"]:
        if not t.get("period"):
            rows[t["school"]].append(t)
    return rows


# Courses with no lecture to discuss, such as thesis credits and internships.
# Different teachers shown per course title.
TEACHERS = 3
SKIP = ("논문", "지도교수", "연구지도", "개별연구", "취업", "인턴", "현장실습", "졸업", "채플")


def when(term):
    return term.replace("여름", "1.5").replace("겨울", "2.5")


def lectures(offerings, level, limit, instructors=False):
    """Most recent first. Teachers change from year to year, so show who taught in which term.

    A course without a term is a stated duty, not a dated opening.
    """
    groups, total = shown(offerings, level, limit)
    texts = []
    for group in groups:
        if instructors:
            notes = [", ".join(o["instructors"]) + " " + (o["terms"][0] if o["terms"] else "학기 미확인")
                     for o in group[:TEACHERS]]
            if len(group) > TEACHERS:
                notes.append(f"그 밖의 담당 {len(group) - TEACHERS}건")
        else:
            terms = sorted({t for o in group for t in o["terms"]}, key=when, reverse=True)
            notes = [terms[0] + (f" 등 {len(terms)}개 학기" if len(terms) > 1 else "") if terms else "학기 미확인"]
        texts.append(f"{flat(group[0]['title'])}({'; '.join(notes)})")
    return ", ".join(texts) + (f" 외 {total - limit}개" if total > limit else "")


def shown(offerings, level, limit):
    """The offerings behind the first titles that lectures() prints, in the same order."""
    rows = collections.defaultdict(list)
    for o in offerings:
        if o["level"] == level and not any(w in o["title"] for w in SKIP):
            rows["".join(o["title"].split())].append(o)
    for group in rows.values():
        group.sort(key=lambda o: ", ".join(o["instructors"]))
        group.sort(key=lambda o: when((o["terms"] or [""])[0]), reverse=True)
    groups = sorted(rows.values(), key=lambda g: g[0]["title"])
    groups.sort(key=lambda g: when((g[0]["terms"] or [""])[0]), reverse=True)
    return groups[:limit], len(groups)


def proofs(offerings, limit, field):
    """Links for exactly the courses that are printed, plus the full record when they do not all fit."""
    groups, _ = shown(offerings, "대학원", limit)
    urls = list(dict.fromkeys(u for g in groups for o in g[:TEACHERS] for u in o["sources"]))
    text = " ".join(link(f"출처{i}", u) for i, u in enumerate(urls[:LINKS], 1))
    if len(urls) > LINKS:
        text += f" 외 {len(urls) - LINKS}개. " + link("전체 강좌 근거", f"{RAW}graphs/{field}/courses.json")
    return text


def observed(offerings, level):
    """Regular terms with at least one recorded course. A missing term is unverified, not empty."""
    return sorted({t for o in offerings if o["level"] == level for t in o["terms"] if t[5:] in ("1", "2")})


def stage1(graph, field, school, code, faculty):
    lines = [f"# {school} · {FIELDS[field]} · 1단계", "",
             "지도 분야와 대학원 수업만 담았다. 기록이 없는 것은 없다는 뜻이 아니라 미확인이다.",
             f"과정 기준 {graph['catalog_date']}, 교수 소개 기준 {graph['profile_date']}.", "",
             "## 누가 어떤 연구를 지도할 수 있을까", ""]
    offered = [o for o in graph["offerings"] if o["school"] == school]
    for t in faculty:
        name = t["name"] + (f"({t['name_ko']})" if t.get("name_ko") else "")
        parts = [f"**{name}**: {flat(t['research']) or '연구 분야 미확인'}"]
        if t.get("lab"):
            parts.append("연구실 " + link(flat(t["lab"][0]), t["lab"][1]))
        own = [o for o in offered if t["id"] in o["faculty"]]
        for level, limit in (("대학원", 5), ("학부", 3), ("미확인", 3)):
            if text := lectures(own, level, limit):
                parts.append(f"맡은 {'과정 미확인' if level == '미확인' else level} 수업 {text}")
        if t.get("taught_unspecified_level"):
            parts.append(f"담당 이력 {flat(t['taught_unspecified_level'])}(대학원 수업인지 미확인)")
        if t.get("scope"):
            parts.append(f"명단 범위: {flat(t['scope'])}")
        lines.append("- " + ". ".join(parts) + ". " + link("출처", t["source"]))
    if not faculty:
        lines.append("교수 기록 미확인.")
    lines += ["", "## 대학원에서 어떤 수업을 찾아볼 수 있을까", ""]
    graduate = [p for p in graph["programs"] if p["institution"] == school and "대학원" in p["kind"]]
    for p in graduate:
        note = " (관련 후보 과정)" if p["group"] == "관련 후보" else ""
        lines.append(f"### {flat(p['major'])} · {p['degree']} · {p['kind']}{note}")
        lines += ["", link("과정 출처", graph["sources"].get(str(p["ref"]), "")), ""]
        titles = list(dict.fromkeys(flat(c["title"]) for c in p["curriculum"]))
        lines.append("과목: " + ", ".join(titles) if titles else "과목 목록 미확인.")
        for ref in dict.fromkeys(str(c["ref"]) for c in p["curriculum"]):
            if ref != str(p["ref"]):
                lines += ["", link("교육과정 출처", graph["sources"][ref])]
        opened = [o for o in offered if p["id"] in o["programs"]]
        dated, stated = [o for o in opened if o["terms"]], [o for o in opened if not o["terms"]]
        if text := lectures(dated, "대학원", 30, True):
            lines += ["", "시간표에서 확인한 수업(담당과 그 담당이 맡은 가장 최근 학기): " + text + ". "
                      + proofs(dated, 30, field)]
        if text := lectures(stated, "대학원", 15, True):
            lines += ["", "담당 과목으로만 적힌 수업(열린 학기 미확인): " + text.replace(" 학기 미확인", "") + ". "
                      + proofs(stated, 15, field)]
        lines.append("")
    if not graduate:
        lines += ["대학원 과정 기록 미확인. 학부 과정은 진학할 대학원으로 안내하지 않는다.", ""]
    if terms := observed(offered, "대학원"):
        lines += [f"대학원 시간표를 확인한 학기: {', '.join(terms)}. 적히지 않은 학기는 미확인이다."
                  + (" 한 해만 확인했으므로 담당 교수가 늘 같다고 볼 수 없다." if len({t[:4] for t in terms}) == 1 else ""), ""]
    lines += ["담당 교수는 해마다 바뀔 수 있다. 학기가 적힌 수업은 그 학기 시간표에 있었다. 2027-1은 미리 공개된 시간표라 바뀔 수 있다. 다음에도 열리는지는 학교에서 확인한다. 과목 줄에 있는 이름은 교육과정에서 가져왔으며 열린 학기는 미확인이다.", "",
              "## 여기까지 답했다면", "",
              "먼저 위 내용만으로 답한다. 그다음은 학생이 한 말에 따라 다르다.", "",
              f"- 처음부터 교수의 인연까지 물었다면 되묻지 않고 [2단계](<{RAW}guide/{field}/{code}-2.md>)로 간다.",
              "- 이미 원하지 않는다고 했다면 다시 묻지 않는다.",
              "- 아직 말하지 않았다면 답변 끝에서 한 번 묻고 답을 기다린다.", "", f"> {ASK}"]
    return "\n".join(lines) + "\n"


def stage2(graph, field, school, code, faculty, where, limit=COAUTHORS):
    names = {t["id"]: t for t in graph["faculty"]}

    def person(entry):
        uid = entry.get("faculty_id")
        if uid not in names:
            return entry["name"]
        t = names[uid]
        page = where.get(t["school"])
        label = f"{t['name']}({t['school']})"
        return link(label, f"{RAW}guide/{field}/{page}-1.md") if page else label

    def sources(urls):
        return " ".join(link(f"출처{i}", u) for i, u in enumerate(dict.fromkeys(urls), 1))

    lines = [f"# {school} · {FIELDS[field]} · 2단계", "",
             "교수의 옛 지도교수, 함께 배운 동료, 공동연구자까지 한 번 더 넓힌 기록이다. "
             f"[1단계](<{RAW}guide/{field}/{code}-1.md>)로 먼저 답하고 학생이 원할 때 사용한다.", "",
             "연결이 없으면 모르는 것이다. 지금도 가까운 사이인지, 소개해 줄 수 있는지, "
             "학생을 모집하는지는 모두 미확인이므로 면담 질문으로 바꾼다.", ""]
    empty = []
    papers = collections.defaultdict(list)
    for p in graph["papers"]:
        for uid in p["authors"]:
            papers[uid].append(p)
    for t in faculty:
        uid, rows = t["id"], []
        e = graph["experience"].get(uid, {})
        profiles = {(n["relation"], n["name"]): n for n in graph["neighbor_profiles"].get(uid, [])}
        if e.get("doctorate", [""])[0]:
            rows.append(f"- 박사 이력: {flat(e['doctorate'][0])}. " + link("출처", e["doctorate"][1]))
        for key, label, source in (("advisors", "박사 지도교수", "advisor_source"),
                                   ("postdoc_mentors", "박사후 멘토", "postdoc_source"),
                                   ("committee_chairs", "논문위원장(지도교수인지는 별도 확인)", "committee_source")):
            for name in e.get(key, []):
                n = profiles.get((key, name))
                proof = e.get("advisor_evidence", {}).get(name, [""])[0] if key == "advisors" else ""
                rows.append(f"- {label}: {name}" + (f", 연구 분야 {flat(n['research'])}" if n else "") + ". "
                            + sources(filter(None, [proof or e.get(source) or (n or {}).get("relation_source")
                                                    or e["doctorate"][1], (n or {}).get("source")])))
        members = e.get("committee_members", [])
        if members:
            rows.append("- 박사논문 심사위원: " + ", ".join(name for name, _ in members) + ". "
                        + sources(url for _, url in members))
        for guess in e.get("likely_advisors", []):
            rows.append(f"- 지도교수로 추정(확인된 사실 아님): {guess['name']}. " + sources(guess["sources"]))
        for place, role, source in e.get("appointments", []):
            rows.append(f"- 경력: {flat(place)} {flat(role)}. " + link("출처", source))
        known = set()
        for p in graph["peers"].get(uid, []):
            known.add(p.get("faculty_id"))
            rows.append(f"- 같은 시기에 함께 배운 동료: {person(p)}, 지도교수 {p['advisor']}, "
                        f"연구 분야 {flat(p['research'])}. " + sources(p["sources"]))
        family = collections.defaultdict(list)
        for p in graph["lineage"].get(uid, []):
            if p["faculty_id"] not in known:
                family[p["advisor"]].append(p)
        for advisor, members in family.items():
            rows.append(f"- 같은 스승 {advisor}에게 배운 사람(시기가 겹쳤는지는 미확인): " + "; ".join(
                f"{person(p)} {short(p['research'])}".strip() for p in members) + ". "
                + sources(u for p in members for u in p["sources"]))
        for p in graph["chair_peers"].get(uid, []):
            rows.append(f"- 같은 논문위원장 아래 있던 사람: {person(p)}. " + sources(p["sources"]))
        together = collections.defaultdict(list)
        for p in papers[uid]:
            for other in p["authors"]:
                if other != uid:
                    together[other].append(p)
        for other, shared in sorted(together.items(), key=lambda x: (-len(x[1]), x[0])):
            rows.append(f"- 자료 안의 공동연구자: {person({'faculty_id': other})}, "
                        f"연구 분야 {flat(names[other]['research'])}, 함께 쓴 논문 {len(shared)}편. "
                        + sources(p["source"] for p in shared[:2]))
        works = collections.defaultdict(list)
        for work in graph["network"].get(uid, []):
            for name, places in work["coauthors"]:
                works[spelling(name)].append((name, work, places))
        # Count papers, not list entries.
        ranked = sorted(((" ".join(items[0][0].split()), items, len({w.get("doi") or w["title"] for _, w, _ in items}))
                         for items in works.values()), key=lambda x: (-x[2], x[0]))
        for name, items, count in ranked[:limit]:
            _, work, places = items[0]
            rows.append(f"- 공동연구자: {name}" + (f"(논문 당시 {flat('; '.join(places))})" if places else "")
                        + f", 이 자료에서 함께 쓴 논문 {count}편. 예: {flat(work['title'])}. " + link("출처", work["source"]))
        if len(ranked) > limit:
            rows.append(f"- 공동연구자 이름 표기 {len(ranked) - limit}개 더 있음(같은 사람의 다른 표기일 수 있음). "
                        + link("전체 논문 목록", f"{RAW}graphs/{field}/publications.csv"))
        if graph["cv"].get(uid):
            rows.append("- " + link("이력서", graph["cv"][uid]))
        if rows:
            lines += [f"## {t['name']}", "", f"연구 분야: {flat(t['research']) or '미확인'}", "", *rows, ""]
        else:
            empty.append(t["name"])
    if empty:
        lines += ["## 아직 연결을 찾지 못한 교수", "", ", ".join(empty) + ". 인연이 없다는 뜻이 아니다.", ""]
    return "\n".join(lines).rstrip() + "\n"


def index(field, where, groups, linked):
    lines = [f"# {FIELDS[field]} 학교 목록", "",
             "학교를 정했으면 해당 학교의 1단계를 연다. 아직 정하지 않았으면 "
             f"[연구 분야별 교수 목록](<{RAW}guide/{field}/faculty.md>)에서 관심 주제를 먼저 찾는다.", "",
             "| 학교 | 교수 기록 | 1단계: 지도 분야와 수업 | 연결을 찾은 교수 |", "|---|---:|---|---:|"]
    for school, code in sorted(where.items()):
        lines.append(f"| {school} | {len(groups[school])} | [열기](<{RAW}guide/{field}/{code}-1.md>) | {linked[school]} |")
    return "\n".join(lines) + "\n"


def roster(field, where, groups):
    """Return {file name: text}. Split by school when one page would be too long."""
    parts, size = [[]], 0
    for school in sorted(groups):
        rows = [f"{t['name']}({short(t['research'], 120)})" + (f" [{flat(t['scope'])}]" if t.get("scope") else "")
                for t in groups[school] if t["research"].strip()]
        if rows:
            label = link(school, f"{RAW}guide/{field}/{where[school]}-1.md") if school in where else school
            line = f"- {label}: " + "; ".join(rows)
            if size + len(line.encode("utf8")) > PAGE_BYTES - 3000:
                parts.append([])
                size = 0
            parts[-1].append((school, line))
            size += len(line.encode("utf8")) + 1
    names = ["faculty.md"] + [f"faculty-{n}.md" for n in range(2, len(parts) + 1)]
    guide = [f"{link(f'{part[0][0]}부터 {part[-1][0]}까지', f'{RAW}guide/{field}/{name}')}"
             for name, part in zip(names, parts)]
    pages = {}
    for name, part in zip(names, parts):
        lines = [f"# {FIELDS[field]} 교수와 연구 분야", "",
                 "관심 주제와 뜻이 비슷한 말, 영어 표현까지 함께 찾는다. 후보를 찾으면 그 학교의 1단계를 열어 수업을 확인한다.", "",
                 "대괄호는 명단의 범위다. [관련 후보]는 통계학이나 사회학 전공이 아닌 인접 학과의 교수이고, 겸임·초빙·학부 명단도 그대로 적었다. "
                 "추천할 때 이 범위를 함께 알리고, 대학원생을 지도할 수 있는지는 학교에서 확인하도록 안내한다.", ""]
        if len(parts) > 1:
            lines += [f"학교 이름순으로 {len(parts)}개 파일에 나눠 담았다. 모두 열어 찾는다: " + " · ".join(guide), ""]
        pages[name] = "\n".join(lines + [line for _, line in part]) + "\n"
    return pages


def rules_page():
    """A readable table of every thesis rule in the graphs."""
    word = {True: "예", False: "아니요", None: "미확인"}
    rules = read("statistics", "expanded")["thesis_rules"]
    lines = ["# 학교별 박사논문 심사 규정", "",
             f"심사위원 명단으로 지도교수를 추정할 때 쓰는 규정 {len(rules)}건이다. "
             f"학교 {len({r['school'] for r in rules})}곳의 공개 원문에서 확인했다. "
             "쓰는 방법은 [데이터 명세](DATA.md#학교-규정으로-후보를-좁히는-법), "
             "이렇게 나눈 이유는 [설계 기록](DESIGN.md#6-학교마다-다른-심사-규정)에 있다.", "",
             "“미확인”은 원문에 그 내용이 없거나 찾지 못했다는 뜻이며 “아니요”가 아니다. "
             "적용 범위와 확인한 시기 밖의 학위에는 그대로 적용하지 않는다.", "",
             "| 학교와 적용 범위 | 최소 위원 | 지도교수 포함 | 지도교수가 위원장 가능 | 지도교수가 위원장을 맡음 | 확인한 판 | 적혀 있던 말 |",
             "|---|---:|---|---|---|---|---|"]
    for r in rules:
        note = f" ({flat(r['note'])})" if r.get("note") else ""
        lines.append(f"| {r['school']}, {flat(r['scope'])} | {r['min_members']} | {word[r['advisor_included']]} | "
                     f"{word[r['advisor_may_chair']]} | {word[r['advisor_is_chair']]} | {flat(r['in_force'])} | "
                     f"“{flat(r['quote'])}” [{flat(r['clause'])}](<{r['source']}>){note} |")
    return "\n".join(lines) + "\n"


def build():
    """Return {relative path: text} for every generated page."""
    pages = {}
    for field in FIELDS:
        basic, expanded = read(field, "basic"), read(field, "expanded")
        other = read(next(f for f in FIELDS if f != field), "basic")
        where, groups, linked = codes(basic, other), people(basic), {}
        for school, code in where.items():
            pages[f"{field}/{code}-1.md"] = stage1(basic, field, school, code, groups[school])
            for limit in range(COAUTHORS, 0, -1):
                text = stage2(expanded, field, school, code, groups[school], where, limit)
                if len(text.encode("utf8")) <= PAGE_BYTES:
                    break
            linked[school] = sum(line.startswith("## ") for line in text.splitlines()) - ("## 아직" in text)
            pages[f"{field}/{code}-2.md"] = text
        pages[f"{field}/index.md"] = index(field, where, groups, linked)
        pages.update({f"{field}/{name}": text for name, text in roster(field, where, groups).items()})
    return pages


if __name__ == "__main__":
    pages = build()
    for old in OUT.glob("*/*.md"):
        if old.relative_to(OUT).as_posix() not in pages:
            old.unlink()
    for name, text in pages.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf8"))
    (ROOT.parent / "THESIS_RULES.md").write_bytes(rules_page().encode("utf8"))
    print(len(pages), "pages", sum(len(t.encode("utf8")) for t in pages.values()), "bytes")
