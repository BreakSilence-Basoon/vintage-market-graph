# 입력 자료와 출력 규격

파일은 UTF-8 TSV다. 헤더와 열 순서는 예제와 같아야 한다. 공백으로 채운 값, 중복 코드, 빠진 열은 거부한다. 코드는 대문자로 시작하는 2~32자의 영문 대문자·숫자·밑줄·붙임표 조합이다. 실명이나 계정 핸들을 개인 코드로 쓰지 않는다.

이 표는 분석용 사본이다. 판매처와 팔로워의 실제 계정명을 보존하는 [로컬 원장](measurement.ko.md)과 구분한다. 관계 자료가 불완전하면 [자료 유형 판정](protocol.ko.md)부터 적용한다.

## 판매처

[예제](../examples/synthetic/shops.tsv)를 참고해 `private/analysis/shops.tsv`를 만든다. 같은 모집 회차와 기준일에 속한 판매처만 포함한다.

| 열 | 값 |
| --- | --- |
| shop_id | 판매처별 고유 코드 |
| name | 표시용 별칭 |
| channel | online, offline, both, unknown |
| genres | 구분 기호로 세로줄을 쓴 중복 없는 태그 집합 또는 unknown |
| price_band | low, mid, high, unknown |
| person_free | yes, no, unknown |

[본조사 측정 규칙](measurement.ko.md)에 따라 기준일 직전 90일간 최근 의류 상품 20개까지의 공개 판매가를 원화로 기록한다. 품목별로 5개 미만이면 해당 품목의 가격대는 보류한다. 같은 품목의 가격 중앙값을 비교하고 비교 집단의 하위·상위 삼분위 경계로 구간을 고정한다. 두 경계가 같거나 비교 대상이 3곳 미만이면 unknown을 쓴다. 기획 단계에서는 목표 가격대를 별도 표기하고 관측값과 구분한다.

인물 없는 연출은 판정 가능한 최신 상품 게시물 12개 첫 화면을 기준으로 얼굴, 손, 신체 일부 및 착용 인물이 전혀 없을 때 yes, 하나라도 있으면 no로 기록한다. 12개가 안 되면 unknown이다. 이 특성은 본조사의 운영 유사도와 별도로 비교한다.

## 팔로우

[예제](../examples/synthetic/observations.tsv)처럼 `private/analysis/observations.tsv`의 첫 열은 person_id, 나머지 열은 판매처 파일 순서와 동일한 코드다. 1은 확인된 팔로우, 0은 확인된 비팔로우, ?는 미확인이다. 허용된 자료가 없으면 파일을 생략한다. 계획상의 숍은 특성 비교에만 포함하고 관계 자료의 열에서 제외한다. 특성 비교용과 관계 분석용 입력은 별도 사본을 사용한다. 실측 행과 합성 행을 섞지 않는다.

```sh
uv run --locked vmg analyze --target K001 --min-shared 2
```

K001은 기준 판매처 예시다. 실행하면 같은 입력 폴더의 results 아래 최신 결과를 교체한다. `summary.json`에는 입력 체크섬, 비교 기준, 누락 칸 수, 순위, 판매처 쌍별 수치를 기록한다. `graph.html`은 외부 통신 없이 실행한다. 운영 유사도는 0~1이고 coverage는 두 숍에서 모두 관측한 특성의 배점 비율이다. 순위가 동률이면 입력 순서를 유지한다.

일반 입력 `vmg analyze`의 `pair_scope`는 `observed_counts_only`다. 행렬만으로는 모집 범위와 미확인 관계의 발생 과정을 검증할 수 없다. 따라서 모든 칸이 채워져 있어도 a, b, comparable, shared, qualifies만 남기고 나머지 쌍별 필드는 null로 둔다. ranking은 운영 특성만 비교한다. 합성 자료로 수식을 점검하는 `vmg demo`는 `synthetic`으로 표시한다. 근거를 검토한 자료는 [통합 분석](analysis-run.ko.md)을 이용한다.

| 쌍별 항목 | 해석 |
| --- | --- |
| a, b, comparable | 판매처 코드 두 개와 둘 다 판정 가능한 행 수 |
| n_a, n_b, shared, union | 비교 가능 범위 내 두 팔로우 수, 교집합, 합집합 |
| jaccard, cosine, expected, lift | [조사 계획](protocol.ko.md)의 식을 적용한다. 정의할 수 없으면 null이다. |
| adjusted | 관측자별 기여를 보정한 공통 수 |
| qualifies | 표시 기준을 충족하는지 나타낸다. 유의성 검정과 별개다. |

관계 파일이 없으면 pairs는 빈 목록이다. 화면에서 선을 숨겨도 계산 파일에는 모든 쌍이 남는다. 비교 대상 n곳의 쌍 수는 n(n−1)/2다. 대규모 연구에서는 자료를 나누기 전에 메모리와 쌍별 비교 가능 수를 점검한다.
