"""One place for the rule that turns a committee list into a likely advisor. Python 3.10+.

An estimate never becomes hasAdvisor. When the evidence is thin or split, the answer is None.
"""
MIN_PAPERS = 3


def estimate(papers, chair=None, rule=None):
    """Return (name or None, reason).

    papers: {committee member: joint papers written around the doctoral years}
    chair: the committee chair, or None when unknown
    rule: an entry of thesis_rules, passed only when its scope and period cover this degree
    """
    counts = {name: len(set(items)) for name, items in papers.items()}
    barred = bool(rule) and rule["advisor_may_chair"] is False
    if barred:
        if chair is None:
            return None, "위원장을 몰라 규정을 적용할 수 없음"
        counts.pop(chair, None)
    ranked = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
    if not ranked or ranked[0][1] < MIN_PAPERS:
        return None, f"공동논문 {MIN_PAPERS}편 미만"
    (name, first), second = ranked[0], ranked[1][1] if len(ranked) > 1 else 0
    if first == second:
        return None, "가장 많은 위원이 둘 이상"
    if chair is not None and not barred:
        if name != chair:
            return None, "위원장과 다른 사람"
        return name, "위원장과 일치"
    if rule and rule["advisor_is_chair"]:
        return None, "위원장이 지도교수인 학교인데 위원장을 모름"
    if first <= 2 * second:
        return None, "다음 위원의 두 배를 넘지 않음"
    return name, "다음 위원의 두 배 초과"
