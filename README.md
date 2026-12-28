# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

한국에서 빈티지 의류를 판매하는 숍을 조사하고, **상품 구성이 가까운 곳과 팔로워가 겹치는 곳이 얼마나 일치하는지** 비교하는 연구 도구다.

[검사 결과](https://github.com/BreakSilence-Basoon/vintage-market-graph/actions/workflows/reproduce.yml) · [연구 질문과 한계](RESEARCH.md) · [조사 계획](docs/protocol.ko.md) · [분류표](docs/codebook.ko.md) · [문서 목록](INDEX.md) · [인용](CITATION.cff)

## 합성 자료로 시작하기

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
2. **판매처 비교** — 장르, 영업 경로, 가격대, 인물 없는 연출 여부를 같은 기준으로 기록한다. 새로 기획한 숍도 비교 기준으로 넣을 수 있다. [입력 규격](docs/schema.md)
3. **공동 팔로우 분석** — 사용이 허용된 관계 자료가 있을 때만 실행한다. 자료가 없으면 운영 특성만 비교한다. 팔로워 수로 교집합을 추정하지 않는다.
4. **후보 검토** — 사진 구도와 공개 반응을 같은 형식의 게시물끼리 비교한다. 유사도가 높은 숍이 더 잘 팔린다는 뜻은 아니다.

## 재현과 기여

```sh
uv run --locked python -m unittest discover -s tests -v
uv run --locked vmg demo
uv run --locked python ci/reproduce.py
```

[기여 안내](CONTRIBUTING.md) · [자료 보호](SECURITY.md) · [이용 조건](LICENSING.md) · [연구 코드 색인](documents.tsv) · [작업 규칙](AGENTS.md)
