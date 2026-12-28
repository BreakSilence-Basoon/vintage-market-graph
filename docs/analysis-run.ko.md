# 상품 관측에서 군집과 참고 사례까지

[연구계획](protocol.ko.md) · [측정 기준](measurement.ko.md) · [수식과 반례](graph-methods.ko.md) · [실행 코드](../src/vintage_market_graph/study.py)

## 가장 빠른 재현

저장소 루트에서 Python 3.11–3.14와 uv를 사용한다.

```sh
uv sync --locked
uv run --locked vmg study-demo
uv run --locked vmg study-demo --route B
uv run --locked vmg study-demo --planned
uv run --locked python -m unittest discover -s tests
```

기본 실행은 `examples/synthetic/results/active-D/`에 입력 예시 `input.json`, 집계값 `study.json`, 대화형 `study.html`을 쓴다. 경로 A·B·C·D는 `--route`로 고른다. `--planned`는 기획 목표를 별도 행으로 더하고 결과를 `planned-D` 등으로 나눈다. 각 폴더의 같은 이름 파일은 다시 실행하면 교체된다. 브라우저에서 보고서를 열어 숍을 검색하고 최소 공통 계정 수와 선택 숍의 연결을 바꿀 수 있다. 필터는 표시만 바꾼다. 실제 로컬 입력과 생성 데이터는 함께 읽지 않는다.

### 미리 넣은 정답으로 검산하기

[생성기](../src/vintage_market_graph/scenarios.py)는 판매처 15곳에 5곳씩 3개의 관심 집단을 의도적으로 만들었다. 20점씩 상품 300개, 게시물 240개, 계정 180개를 사용한다. 144개 계정은 한 집단의 다섯 숍을 따르고, 12개는 전체 숍, 나머지 24개는 한 곳씩 따른다. D에서는 마지막 네 행에 각각 한 칸을 가린다.

| 자료 경로 | 관계 분석에 쓰는 행 | 합성 자료에서 확인할 결과 |
| --- | ---: | --- |
| A · 판매처만 | 0 | 운영 비교와 게시물 사례. 연결 및 군집 없음 |
| B · 일부 관계 | 완전 표본 없음 | 함께 확인한 양수만. 겹침 비율·관계 순위·군집 보류 |
| C · 같은 시점의 완전 명단 | 180 | 105쌍. 다섯 곳씩 세 군집. 별도 독립 분모가 없어 리프트 보류 |
| D · 고정 공통 표본 | 176 | 105쌍. 다섯 곳씩 세 군집. 처음 두 숍의 교집합 60, 합집합 64 |

D에서 자카드는 60/64이고 첫 숍을 팔로우하는 계정 중 둘째도 팔로우하는 비율은 60/62다. 네 개의 부분 행을 포함하면 분모가 달라진다. 군집을 복원한 것은 이 예제에서의 계산 검증이다. 국내 시장의 실제 군집 수나 표본 대표성에 대한 근거가 되지 않는다. [통합 검사](../tests/test_study.py)와 [군집 반례](../tests/test_cluster.py)를 함께 본다.

## 입력 준비

로컬 원장에서 별도 검토를 마친 **가명 코드·판정값**만 분석 사본에 넣는다. 예시 입력의 구조를 참고하되 합성 행을 실제 관측에 복사하지 않는다. 판매처 하나당 대표 코드 하나, 계정 하나당 회차 내에서만 일관된 임의 코드 하나가 필요하다.

| JSON 키 | 단위 및 조건 |
| --- | --- |
| synthetic, as_of, target, require_person_free | 실자료는 false, 한국 기준일 T(YYYY-MM-DD), 기준 판매처 코드, 인물 없는 제작 조건의 사전 결정 |
| shops | [표 규격](schema.md)의 여섯 필드. 비공개 별칭을 쓴다. 영업 중인 숍의 장르·가격·연출은 상품과 게시물에서 다시 계산한다. 기획 목표에만 planned=true와 category, price_krw, 목표 장르를 추가한다. |
| products | shop_id, product_id, listed_on, category(01~05), price_krw, full_price_krw, tags. 가격은 정수 원화 또는 null이다. 검토한 태그만 배열로 제공한다. 날짜가 불명확하면 null이다. |
| posts | shop_id, post_id, observed_on, age_days(T에서 게시일까지 일수), purpose, format, product, person, background, composition, type_position, likes, comments, followers, special, event. 신체 일부가 보여도 person=true, 미확인은 null이다. 반올림된 팔로워 수, 숨겨진 수치는 null이다. special은 참여 조건·고정·협찬 등 별도 층을, event는 행사 여부를 나타낸다. |
| sources, sizes | 판매처별 발견 경로 코드 목록과 비교할 관측 규모. 규모가 없으면 검증된 공통 행의 각 열 합을 사용한다. |
| observations | 계정 코드별 숍별 1·0·null. 기획 목표 열은 제외한다. A는 빈 객체다. |
| frame | route는 A/B/C/D. 관계 사용 시 source_id, reviewed, permitted, as_of, roster를 기록한다. C와 D에는 common_snapshot과 absence_verified 확인이 필요하다. C에는 complete_lists=true, D에는 common_sample=true, single_shop_recruitment=false가 필요하다. |
| reviews | 선택한 이중 판정 표본의 shop_id, field, first, second. category별 교차표, 일치율, Cohen의 κ와 미판정 수를 계산한다. 독립 판정이 없으면 빈 배열이다. |

중복 상품과 게시물은 조사자가 공식 원본부터 정렬한 뒤 첫 기록을 사용한다. 동일 날짜는 코드 오름차순이다. 같은 게시물의 다른 관측일을 반복 측정하려면 판본을 분리한다. 최근 9칸은 게시 시점 기준이다. 부가 함수 `measure.image_metrics(rgb)`는 확보한 sRGB 배열의 채도·명도 중앙값과 명도의 90–10분위 차이를 계산한다. 픽셀 자료가 없으면 색채는 측정하지 않는다.

## 실행과 검토

```sh
uv run --locked vmg study
```

`private/study/input.json`을 읽고 `private/study/results/<경로>/`에 결과를 쓴다. 입력 내용의 정규화된 JSON 지문이 결과에 남는다. 사용 권한, 모집 방식, 관측 범위, 공개 가능성은 파일만으로 증명할 수 없다. 판단이 불충분하면 A 또는 B로 구분한다. 분석 결과도 개인용이며 공개 전 별도 검토한다. 기존 `vmg analyze`는 수식 검산용이다. 실자료 경로별 보고에는 `vmg study`를 사용한다.

1. [측정](../src/vintage_market_graph/measure.py)에서 상품을 정리하고 동일 주력 품목의 가격 경계, 10·20·30% 장르 분류, 9칸 구도와 최근 12개 이미지 판정을 계산한다.
2. [포지셔닝](../src/vintage_market_graph/positioning.py)에서 85점·70점 대상, 동점, 가격과 채널, 출처·대형 숍 제외, 두 구간의 반응, 제작 조건에 맞는 후보와 대조 사례를 분리한다. 같은 채널에서만 장르와 공동 팔로우의 Spearman 순위 상관을 제시한다.
3. [군집](../src/vintage_market_graph/cluster.py)은 동일 관측 집단에서만 실행한다. NumPy의 PCG64 난수 생성기를 사용한다. 시드 20261229에서 시작해 k-means++ 20회, 회당 최대 300회 반복한다. 공통 수 1·2·5 기준별로 유효한 분할에 대해 계정 행을 200회 복원추출한다. 2개 기준에서 군집별 평균 최대 자카드가 모두 0.75 이상일 때 지도를 제시한다. 다른 기준에서 같은 안정 집합이 유지되지 않으면 민감하다고 표시한다.
4. [보고서](../src/vintage_market_graph/study_report.py)에서 연결의 근거, 비교 범위, 관측에서 빠진 수와 보류 이유를 확인한다. 좌표의 거리는 추정된 선호 거리로 해석하지 않는다.

## 판매처가 제공한 양수 명단을 조합하는 경우

`vmg study --panel`은 A 입력과 로컬의 검토된 명단을 결합해 B 보고서만 만든다. 다운로드·게시·외부 전송은 수행하지 않는다. 명부에 빠진 이용자가 특정 숍을 팔로우하지 않는다고 간주하지 않는다.

`private/study/panel/manifest.json`의 형식 예시는 다음과 같다. 실제로 이용 범위와 기한을 확인하기 전에는 검토 항목을 켜지 않는다.

```json
{
  "route": "B", "source_id": "R01", "as_of": "2026-12-29",
  "reviewed": false, "permitted": false, "retain_until": "2027-01-31",
  "files": [{"shop_id":"S01","file":"part-1.json"},{"shop_id":"S02","file":"part-2.json"}]
}
```

각 파일은 동일 폴더에 둔다. 예시 형태는 `[{"username":"demo_user"}]`, 이를 rows에 넣은 객체 또는 `[{"string_list_data":[{"value":"demo_user"}]}]`다. 특정 서비스의 내보내기 판본과의 호환을 보장하지 않는다. [검사한 범위](../tests/test_panel.py)를 참고한다. 모든 분할 파일을 같은 묶음으로 재처리한다. 묶음 내부에서만 동일 계정을 연결하며 매번 새 대체 코드를 만든다. 이전에 생성한 대체 코드로 두 시점을 연결하지 않는다.

원자료 검토 시 동명이인, 이름 변경과 재사용, 부분 명단, 관측 시점과 보존 기한을 구분한다. 개별 파일 16 MiB, 전체 128 MiB, 행렬 200만 칸과 쌍 기여 200만 건을 초과하면 중단한다. 전체 분석은 판매처 수에 따라 비교 쌍과 행렬 메모리가 크게 증가한다. 처리량 때문에 표본을 임의로 줄이고 같은 조사로 보고하지 않는다.

## 부분 명단이 큰 경우

[B 경로 집계](../src/vintage_market_graph/panel_counts.py)는 관측된 관계만 메모리에 저장한다. 한 계정에서 확인한 판매처가 d곳이면 중복을 제거한 뒤 두 곳을 고르는 d(d−1)/2가지 쌍에 한 번씩 기여한다. 숍 수와 계정 수를 곱한 크기의 표를 만들지 않는다. 두 숍에서 같이 확인된 계정이 하나 이상일 때만 그 쌍을 기록한다. 예를 들어 어떤 계정이 A와 B에서 확인되고 C의 명단이 빠졌다면 AB에 1을 더한다. AC와 BC의 값은 알 수 없다.

```sh
uv run --locked vmg count-panel --demo
```

가상 숍 700개에 0부터 699까지 번호를 매긴다. 가상 계정 100,000개를 번호순으로 배정한다. 각 계정 번호를 700으로 나눈 나머지가 i라면 i와 그 다음 숍에서 관측된다. 마지막 숍 다음은 첫 숍이다. 매장별로 중복을 한 건씩 추가한다. 중복 제거 후 고유 관측 200,000건, 공통 계정이 있는 쌍 700개가 남아야 한다. 600쌍에서는 각각 143개, 100쌍에서는 각각 142개 계정을 확인해야 한다. 이 함수는 모든 쌍을 이 값과 직접 대조한다. 임시 폴더에는 가상 명단만 만들고 종료 시 정리한다. 이 검산은 관계가 드문 구조를 가정한다. 계정마다 수백 개 판매처를 팔로우하는 상황의 처리 성능은 별도로 확인해야 한다.

### 로컬 자료에 적용

범위와 사용 근거를 검토한 자료에만 다음 절차를 적용한다. 앞의 panel 폴더와 같은 `manifest.json`과 분할 파일을 사용한다. 관측 전 정한 실제 비교 대상의 연구 코드 전체를 `private/study/roster.json`에 기록한다. 일부 명단이 빠져도 해당 판매처를 명부에서 삭제하지 않는다. 기획 중인 브랜드는 명부에 넣지 않는다. 예시는 아래와 같다.

```json
{"as_of": "2026-12-29", "roster": ["S01", "S02", "S03"]}
```

`uv run --locked vmg count-panel`은 기준일, 보존 기한과 자료 검토 상태를 대조한 뒤 `private/study/partial-counts-<결과 해시>.json`을 쓴다. 동일한 결과는 같은 파일을 재사용한다. 해시는 집계 결과의 동일성만 나타낸다. 출처·승인·보존 기한은 원장에서 따로 관리한다. 개인 코드나 계정명은 출력하지 않는다. 소수 집단의 조합으로 개인을 추정할 여지가 있어 집계 파일도 비공개로 유지한다.

한 묶음은 숍 4,096곳, 고유 계정 50만 개, 고유 양수 관측 200만 건, 쌍 기여 200만 건까지 허용한다. 파일 수·용량 제한은 위와 같다. 초과할 때 앞부분만 집계하거나 부분합을 더하지 않는다. 서로 다른 묶음을 단순 합산하면 중복 관측을 셀 수 있다. 부분 관측 결과로 비율이나 군집·순위를 추정하지 않는다. 기존 `study --panel`과 C·D 경로의 조건은 유지한다.
