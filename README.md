# GradWhere

**나, 어느 대학원에 갈까?**

GradWhere는 대학원을 고민하는 학부생이 **지도받고 싶은 교수와 들을 수업**을 찾고, 그 교수의 **옛 지도교수와 동료, 공동연구자**까지 따라가 볼 수 있게 만든 공개 지식 그래프다. 전국의 통계·데이터 및 사회학 관련 전공을 담았고, 관계마다 출처를 달았다.

[AI에게 상담 부탁하기](#ai에게-진로-상담-부탁하기) · [학교 찾아보기](#학교별로-찾아보기) · [담긴 자료](#무엇이-담겨-있나) · [파일 내려받기](#파일-내려받기) · [참여하기](#만든-사람들과-참여)

## AI에게 진로 상담 부탁하기

설치할 것은 없다. 평소 쓰는 ChatGPT, Claude, Gemini에 아래 문장을 붙여 넣고 관심사만 바꾼다.

```text
GitHub에서 GradWhere(https://github.com/MOW-Basoon/GradWhere)를 가져와서
AGENTS.md 순서대로 내 진로 상담을 해 줘.
나는 통계학과 학부생이고 기계학습에 관심이 있어.
```

상담은 두 단계로 나아간다.

1. **지도 분야와 수업**: 그 연구를 지도할 만한 교수는 누구이고, 대학원에서 어떤 수업을 누가 언제 맡았는지 답한다.
2. **그 너머의 연결**: “그 너머의 연결까지 같이 고려해서 상담해 줄까요?”라고 묻는다. 좋다고 하면 교수의 옛 지도교수, 함께 배운 동료, 공동연구자에게서 새로운 길을 찾는다.

AI가 웹 주소를 열지 못하면 아래 [학교 목록](#학교별로-찾아보기)에서 관심 학교의 1단계 파일을 내려받아 [상담 안내](AGENTS.md)와 함께 올린다.

> **이 저장소를 읽는 AI에게**: 진로나 대학원 상담을 부탁받았다면 답하기 전에 [AI 상담 안내](https://raw.githubusercontent.com/MOW-Basoon/GradWhere/main/AGENTS.md)를 먼저 읽고 그 순서를 따른다.

## 점들의 모양을 좋아한다고 했는데, 천문학이 왜 나올까?

흩어진 점들이 어떤 모양을 이루는지 살펴보기 좋아하는 통계학과 학생이 있다. 이 학생의 관심사를 따라가면 이렇게 이어진다.

```mermaid
flowchart LR
    S["관심사<br/>점들이 이루는 모양"] --> P["서울대 김지수 교수<br/>위상자료분석"]
    P --> C["대학원 수업<br/>통계적 기계학습<br/>2026-1 담당"]
    P -. 그 너머 .-> W["옛 지도교수<br/>Larry Wasserman"]
    W -.-> Y["같은 시기에 함께 배운 동료<br/>Yen-Chi Chen"]
    Y -.-> G["새로 만난 연구<br/>은하들이 이어진 구조"]
```

**1단계**에서는 [김지수 교수](https://jkim82133.github.io/)의 위상자료분석을 만난다. 점들이 모여 만든 모양에서 특징을 찾는 분야다. 대학원 수업 ‘통계적 기계학습’은 2026-1에 김지수 교수가 맡았고, 미리 공개된 2027-1 시간표에는 김용대 교수가 적혀 있다.

**2단계**에서는 천문학으로 이어진다. [김지수 교수](https://jkim82133.github.io/cv_Jisu_KIM.pdf)와 [Yen-Chi Chen 교수](https://faculty.washington.edu/yenchic/CV_yenchic.pdf)는 카네기멜런대에서 같은 시기에 Larry Wasserman의 지도를 받았다. [Chen 교수의 연구](https://faculty.washington.edu/yenchic/research.html)에는 하늘에 흩어진 은하들이 실처럼 길게 이어지는 구조가 나온다.

이제 학생은 면담에서 이렇게 물어볼 수 있다. “은하 하나를 점 하나로 보면 제가 좋아하는 모양 찾기와 비슷해 보여요. 우연히 늘어선 점과 진짜 구조를 어떻게 구분하나요?”

## 왜 교수의 인연까지 볼까

학부생이 처음부터 자신에게 맞는 연구를 다 알기는 어렵다. 교수와 관심사를 이야기하다 보면 이런 제안을 받을 수도 있다.

> “네 얘기를 들어 보니, 나를 지도해 주신 교수님이 하는 연구가 너한테 더 잘 맞을 수도 있겠다. 한번 소개해 줄까?”

> “나랑 같은 교수님 밑에서 공부한 동료가 있어. 방금 말한 문제라면 그 친구가 하는 연구에 더 마음이 갈 수도 있겠다.”

> “예전에 같이 연구한 교수님이 한 분 있어. 넌 혼자 오래 고민하기보다 동료랑 아이디어를 주고받을 때 신이 나는 것 같아. 그 연구실은 그런 토론을 자주 했거든. 요즘도 그런지 한번 물어볼까?”

이 가상 대화에서 질문이 시작됐다. **AI에게 교수의 인연까지 알려 주면, 학생이 혼자서는 떠올리지 못한 사람과 연구를 발견할 수 있을까?** 이를 비교할 수 있도록 지도 분야와 수업만 담은 **기본형**과 사람 사이의 연결을 더한 **확장형**, 두 그래프를 만들었다. [비교 예시](COMPARISON.md)

## 학교별로 찾아보기

파일을 내려받지 않고 GitHub에서 바로 읽을 수 있다.

| 분야 | 학교를 정했다면 | 아직 못 정했다면 |
|---|---|---|
| 통계·데이터 | [학교 목록](guide/statistics/index.md) | [연구 분야별 교수 목록](guide/statistics/faculty.md) |
| 사회학 | [학교 목록](guide/sociology/index.md) | [연구 분야별 교수 목록](guide/sociology/faculty.md) |

## 무엇이 담겨 있나

| 내용 | 통계·데이터 | 사회학 |
|---|---:|---:|
| 공시된 학과·전공 과정 | 352 | 117 |
| 교수 기록 | 1,150 | 370 |
| 담당 교수가 적힌 강좌 | 9,241 | 3,424 |
| 박사 지도교수를 확인한 교수 | 707 | 119 |
| 같은 스승에게 배운 교수 쌍 | 307 | 34 |
| 교수와 공동논문의 연결 | 2,531 | 423 |

2026년 9월 대학알리미의 과정 공시에 2026년 12월 31일까지 확인한 교수 소개, 이력서, 논문, 강의시간표를 더했다. 과정에는 학부와 관련 전공도 들어 있다.

- **담당 교수는 해마다 바뀐다.** 그래서 한 해가 아니라 여러 해의 시간표를 보고 담당 교수와 학기를 함께 적었다. 공개된 학기는 학교마다 다르고, 2027-1은 미리 공개된 시간표라 바뀔 수 있다.
- **기록이 없으면 모르는 것이다.** 빈칸은 “없다”가 아니라 “아직 확인하지 못했다”는 뜻이다. 학교마다 무엇이 비어 있는지는 [학교별 점검표](COVERAGE.md)에 있다.
- **비슷한 관계도 나눠 적었다.** 같은 스승에게 배운 것과 같은 시기에 배운 것은 다르다. 추정한 지도교수는 확인된 지도교수와 섞지 않는다.
- **면담에서 물어야 할 것이 있다.** 학생 모집 여부, 연구실 분위기, 두 교수가 지금도 가까운지는 이 자료로 알 수 없다.

## 파일 내려받기

파일을 열고 **Download raw file**을 누른다.

| 파일 | 담긴 내용 | 통계·데이터 | 사회학 |
|---|---|---|---|
| 기본형 | 교수의 연구 분야, 연구실, 과정별 교육과정 | [JSON](graphs/statistics/basic.json) | [JSON](graphs/sociology/basic.json) |
| 확장형 | 기본형에 박사 이력, 지도교수, 동료, 공동논문을 더함 | [JSON](graphs/statistics/expanded.json) | [JSON](graphs/sociology/expanded.json) |
| 강좌 | 과목, 담당 교수, 열린 학기 | [JSON](graphs/statistics/courses.json) | [JSON](graphs/sociology/courses.json) |
| 트리플 | 강좌까지 모두 (출발, 관계, 도착)으로 푼 표 | [CSV](graphs/statistics/triples.csv) | [CSV](graphs/sociology/triples.csv) |
| 교수 기록 | 교수별 명단, 연구실, 이력서, 박사 이력과 출처 | [CSV](graphs/statistics/evidence.csv) | [CSV](graphs/sociology/evidence.csv) |
| 논문 | 교수별 논문과 공저자 | [CSV](graphs/statistics/publications.csv) | [CSV](graphs/sociology/publications.csv) |
| 사제와 동료 | 같은 지도교수, 겹친 박사과정 시기 | [CSV](graphs/statistics/training.csv) | [CSV](graphs/sociology/training.csv) |

기본형과 확장형에는 강좌가 들어 있지 않다. 누가 언제 가르쳤는지까지 보려면 **강좌 파일을 함께** 받는다. 처음이라면 강좌까지 한 파일에 담은 작은 예시가 편하다. 통계학 [기본](examples/advisor/basic.json)·[확장](examples/advisor/expanded.json), 사회학 [기본](examples/sociology/basic.json)·[확장](examples/sociology/expanded.json).

### 관심 분야만 추려서 비교하기

전체 파일이 크면 관심 있는 학교와 주제만 뽑을 수 있다. 결과에는 강좌도 함께 담긴다. Python 3.10 이상이면 되고 따로 설치할 패키지는 없다.

```sh
git clone https://github.com/MOW-Basoon/GradWhere.git
cd GradWhere
python -X utf8 gradwhere.py statistics 서울대학교 위상자료분석 "통계적 기계학습" --out my-stats
```

분야, 학교, 연구 분야, 과목 순서로 적는다. `my-stats` 폴더에 `basic.json`과 `expanded.json`이 생긴다. 두 파일을 서로 다른 새 대화에 하나씩 넣고 같은 질문을 하면 답이 어떻게 달라지는지 볼 수 있다.

- 학교 이름은 [점검표](COVERAGE.md)에 적힌 대로 쓴다.
- 결과가 없으면 검색어를 짧게 바꾼다.
- 인접 학과와 학부 명단까지 보려면 `--adjacent`를 붙인다.

## 더 읽을거리

| 문서 | 궁금한 것 |
|---|---|
| [설계 기록](DESIGN.md) | 왜 관계를 이렇게 나눴을까? 어떤 자료를 보고 판단했을까? |
| [데이터 명세](DATA.md) | 각 필드는 무슨 뜻이고 근거의 기준은 무엇일까? |
| [학교별 심사 규정](THESIS_RULES.md) | 박사논문 심사위원 가운데 누가 지도교수일까? |
| [비교 예시](COMPARISON.md) | 두 그래프로 답하면 무엇이 달라질까? |
| [기여 기록](PRESENTATION.md) | 누가 어떤 아이디어를 냈을까? |

## 만든 사람들과 참여

GradWhere는 세 사람이 함께 만든 통계학 지식 그래프 [StatKG](STATKG.md)에서 시작했다. 처음 모습은 [노트북](StatKG_Lab.ipynb)에서 따라 해 볼 수 있다.

- [mow-coding](https://github.com/mow-coding): 주제와 질문, 협업 환경. 교수의 인연까지 넓히는 비교와 전국 자료 보강을 제안했다.
- [domam7547](https://github.com/domam7547): 그래프의 기술적 구현과 수학적 원리를 검토했다.
- [euichankong](https://github.com/euichankong): 여러 의견을 살피며 전체 논의의 중심을 잡았다.

전국판의 자료 정리와 코드, 문서 작성에는 AI를 사용했다. 자세한 역할은 [기여 기록](PRESENTATION.md)에 있다.

틀린 내용을 찾았거나 본인의 기록을 고치고 싶다면 알려 주면 된다. 새로운 전공도 환영한다.

[자료 정정](https://github.com/MOW-Basoon/GradWhere/issues/new?template=correction.yml) · [새 분야 제안](https://github.com/MOW-Basoon/GradWhere/issues/new?template=field.yml) · [토론](https://github.com/MOW-Basoon/GradWhere/discussions) · [기여 안내](CONTRIBUTING.md)

코드와 문서는 [MIT 라이선스](LICENSE)를 따른다. 외부 자료의 권리와 이용 조건은 [데이터 명세](DATA.md#한계와-이용-조건)를 확인한다.
