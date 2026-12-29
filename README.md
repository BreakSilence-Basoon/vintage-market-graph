# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

국내에서 빈티지 의류 브랜드를 운영하거나 창업을 준비할 때 **시장에서의 위치를 파악하고 참고할 만한 숍을 고르는 방법**을 제안한다. 기준 브랜드의 장르, 판매 경로, 같은 품목의 가격대를 다른 숍과 비교하고, 인스타그램에서 실제로 확인한 공동 팔로워가 얼마나 되는지 별도로 살핀다.

**다른 브랜드도 같은 절차로 콘텐츠를 검토할 후보를 찾을 수 있다.** 조회 계정과 기준 브랜드를 구분해 기록한다. 시장 전체에 대한 결론을 내리려면 조사 대상 선정 방식과 관측 범위를 따로 검증해야 한다.

[연구계획 v1.2의 관측 상한](docs/depth.ko.md)은 예비 기록을 검토한 뒤 정했다. 후보 832곳의 명단을 방향별로 한 번씩 읽되, 처음 확인한 순서대로 중복을 제외하고 팔로워는 최대 450개 계정, 숍이 팔로우하는 계정은 최대 50개까지 센다. 미방문 후보 중 미리 층화 추출한 42곳은 같은 방문에서 팔로워를 총 1,000개 계정까지 확인해 관측 범위에 따라 후보가 얼마나 달라지는지 살핀다.

명단이 더 일찍 끝나면 실제 확인 수와 종료 사유를 남긴다. 상한에 도달해도 명단의 완전성은 보장되지 않는다. 기록 순서와 화면 표시 순서를 구분한다. 기존 원본을 보존하고 공통 구간을 넘는 기록은 따로 분석한다.

팔로우 기록이 없는 신규 브랜드는 목표 특성으로 비교할 수 있다. 팔로워 명단이 일부만 보이면 두 숍에서 함께 확인한 계정 수와 관측 범위만 보고한다. 이 자료로 겹침 비율이나 순위를 매기지 않는다.

[검사 결과](https://github.com/BreakSilence-Basoon/vintage-market-graph/actions/workflows/reproduce.yml) · [연구 질문과 한계](RESEARCH.md) · [조사 계획](docs/protocol.ko.md) · [분류표](docs/codebook.ko.md) · [문서 목록](INDEX.md) · [인용](CITATION.cff)

[시작 점검표](docs/readiness.ko.md) · [측정 규칙](docs/measurement.ko.md) · [그래프 분석](docs/graph-methods.ko.md) · [선행연구](docs/evidence.ko.md) · [참고문헌 BibTeX](references.bib)

[통합 분석](docs/analysis-run.ko.md)은 가상 판매처 15곳의 상품과 게시물에서 시작해 운영 비교, 공동 팔로우, 군집 안정성, 참고 사례 선정을 한 번에 재현한다. 아래 명령의 결과는 실제 시장에 대한 추정이 아니다.

```sh
uv run --locked vmg study-demo
```

`examples/synthetic/results/active-D/study.html`

## 합성 자료로 시작하기

데모의 유사도 점수와 순위는 계산 예시다. 데모는 사진 속 인물 유무를 점수에 반영한다. [연구계획 v1.2](docs/protocol.ko.md)에서는 이 항목을 운영 유사도와 분리해 연출 방식을 비교할 때 쓴다.

Python 3.11–3.14와 [uv](https://docs.astral.sh/uv/)를 사용한다. 저장소 루트에서 실행한다.

```sh
uv sync --locked
uv run --locked vmg demo
```

생성된 `examples/synthetic/results/graph.html`을 브라우저에서 연다. 점을 누르면 해당 숍을 중심으로 연결이 바뀐다. 공통 인원 기준을 높여도 연결이 유지되는지 확인할 수 있다. 아래의 운영 특성 순위는 처음 선택한 숍을 기준으로 유지한다. 수치는 같은 폴더의 `summary.json`에 기록한다.

| 합성 예제에서 묻는 질문 | 결과 |
| --- | ---: |
| 가상점 A와 B의 팔로우 여부를 모두 확인할 수 있는 행은 몇 개인가? | 12개 중 10개 |
| 두 곳을 모두 팔로우한 행은 몇 개인가? | 3개 |
| 어느 한 곳이라도 팔로우한 행은 몇 개인가? | 5개 |
| 두 집합의 자카드 유사도는 얼마인가? | 3/5 = 0.60 |

미확인 두 칸을 0으로 바꾸면 같은 자료에서 3/7이 나온다. [실습 노트북](notebooks/01-cofollow.ipynb)에서 두 계산을 재현하고 인접행렬, 차수행렬, 라플라시안, 랜덤 워크 전이행렬을 구한다. 이 수치는 **가상 판매처 8곳과 합성 응답 12건**으로 만든 검산 예제다.

## 연구에 적용하기

1. **국내 판매처 탐색** — `uv run --locked vmg queue`로 지역별 검색 계획과 비공개 장부를 초기화한다. 조사자는 공식 판매 근거와 날짜를 기록한다. [조사 시작과 재개](docs/fieldwork.ko.md)
2. **판매처 비교** — 장르, 판매 경로, 같은 품목의 가격대를 기준으로 운영 유사도를 계산한다. 사진 연출 방식은 별도 항목으로 기록한다. [입력 규격](docs/schema.md)
3. **공동 팔로우 분석** — 사용이 허용된 관계 자료가 있을 때만 실행한다. 자료가 없으면 운영 특성만 비교한다. 팔로워 수로 교집합을 추정하지 않는다.
4. **후보 검토** — 같은 목적과 형식의 게시물끼리 게시 후 경과일을 맞춰 두 기간의 반응을 비교한다. 공개 반응만으로 매출을 추정하지 않는다.

## 재현과 기여

```sh
uv run --locked python -m unittest discover -s tests -v
uv run --locked vmg demo
uv run --locked python ci/reproduce.py
```

[기여 안내](CONTRIBUTING.md) · [자료 보호](SECURITY.md) · [이용 조건](LICENSING.md) · [연구 코드 색인](documents.tsv) · [작업 규칙](AGENTS.md)
