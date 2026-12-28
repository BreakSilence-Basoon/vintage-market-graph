"""Portable Korean study report. Only designated aggregate and display fields enter HTML."""

import json
from base64 import b64encode
from hashlib import sha256
from html import escape


def _text(value):
    return escape(str(value))


def _pct(value):
    return "미확인" if value is None else f"{value:.1%}"


_CHANNEL = {"online": "온라인", "offline": "매장", "both": "온라인·매장 병행"}
_PRICE = {"low": "낮은 가격대", "mid": "중간 가격대", "high": "높은 가격대"}
_STYLE = {"yes": "인물 없음", "no": "인물 포함"}
_TAGS = {
    "romantic": "로맨틱",
    "denim": "데님",
    "layering": "레이어드",
    "sport": "스포츠",
    "kitsch": "키치",
    "gyaru": "갸루",
    "street": "스트릿",
    "mori": "모리",
    "heritage": "헤리티지",
    "sports": "스포츠",
    "classic": "클래식",
    "workwear": "워크웨어",
    "unknown": "장르 미확인",
}
_CATEGORY = {"01": "아우터", "02": "상의", "03": "하의", "04": "원피스·세트", "05": "기타 의류"}
_PURPOSE = {
    "product": "상품 소개",
    "new": "신상품",
    "styling": "스타일링",
    "sale": "할인",
    "event": "행사",
    "other": "기타",
}
_FORMAT = {"image": "사진", "photo": "사진", "carousel": "여러 장", "reel": "릴스", "reels": "릴스"}
_ROUTES = {
    "A": "판매처 특성만 확인",
    "B": "일부 팔로우 확인",
    "C": "완전 명부",
    "D": "고정 공통 표본",
}
_REASONS = {
    "no_common_frame": "전체 판매처를 함께 비교할 팔로우 자료가 없습니다.",
    "incomplete_roster": "완전 명부에 미확인 칸이 남아 있습니다.",
    "no_complete_rows": "모든 판매처의 관계를 확인한 계정이 없습니다.",
    "too_few_connected_shops": "다른 곳과 이어진 숍이 6곳 미만입니다.",
    "disconnected": "연결망이 여러 부분으로 끊겨 있습니다.",
    "eigendecomposition_failed": "고윳값을 계산하지 못했습니다.",
    "no_eigengap": "군집 수를 정할 만큼 고윳값 차이가 크지 않습니다.",
    "normalization_failed": "행별 정규화에 실패했습니다.",
    "no_valid_kmeans_start": "유효한 분할을 찾지 못했습니다.",
    "small_cluster": "3곳 미만인 군집이 있습니다.",
    "unstable": "재표집 평균 일치도가 75%에 못 미치는 군집이 있습니다.",
}


def _label(shop, profile):
    category = _CATEGORY.get(profile.get("category"), "의류")
    price = (
        profile.get("target_price_krw")
        if profile.get("planned")
        else profile.get("median_price_krw")
    )
    kind = "목표가" if profile.get("planned") else "판매가 중앙값"
    summary = f"{category} {kind} {price:,.0f}원" if price is not None else ""
    genres = " · ".join(_TAGS.get(g, g) for g in shop["genres"].split("|"))
    return {
        "name": shop["name"],
        "summary": summary,
        "channel": _CHANNEL.get(shop["channel"], "경로 미확인"),
        "tags": genres,
        "price": _PRICE.get(shop["price_band"], "가격대 미확인"),
        "style": _STYLE.get(shop["person_free"], "인물 여부 미확인"),
    }


def _pick(shop, labels):
    return f'<button class="pick" data-shop="{_text(shop)}">{_text(labels[shop]["name"])}</button>'


def _candidates(positions, labels):
    sections = []
    for tier, heading in (("85", "장르·경로·가격대"), ("70", "가격대 미확인 · 보조 비교")):
        rows = []
        history = positions["sensitivity"]["operations"][tier]
        for item in positions["operations"][tier]:
            sid = item["shop_id"]
            stats = history["candidates"][sid]
            rank = f"{stats['best']}–{stats['worst']}위"
            if stats["best"] == stats["worst"]:
                rank = f"{stats['best']}위"
            entry = labels[sid]
            rows.append(
                f"<li><span>{_text(item['rank'])}</span><div>{_pick(sid, labels)}"
                f"<small>{_text(entry['tags'])} · {_text(entry['channel'])} · {_text(entry['price'])}</small>"
                f"<small>순위 범위 {_text(rank)} · 상위 진입 {_text(stats['top_count'])}/{_text(history['runs'])}회"
                f" · 비교 제외 {_text(stats['unavailable'])}회</small></div>"
                f"<b>{_pct(item['score'])}</b></li>"
            )
        sections.append(
            f"<article><h3>{heading}</h3><ol>{''.join(rows)}</ol>"
            + ("" if rows else "<p>이 기준으로 비교할 후보가 없습니다.</p>")
            + "</article>"
        )
    return (
        "<section><h2>운영 방식이 가까운 숍</h2>"
        "<p>장르 40점, 판매 경로 30점, 동일 품목의 가격대 15점을 적용했습니다. "
        "가격대까지 확인한 85점 집단과 가격대를 뺀 70점 집단을 각각 100%로 환산했습니다. "
        "각 목록은 10위와 동점인 곳까지 보여 줍니다. 조건을 바꿨을 때의 순위 범위와 상위 진입 횟수를 함께 봐 주세요.</p>"
        + '<div class="columns">'
        + "".join(sections)
        + "</div></section>"
    )


def _case_metrics(row):
    parts = []
    for key, title in (("early", "앞 42일"), ("late", "뒤 42일")):
        period = row[key]
        parts.append(
            f"<small>{title} · {period['n']:,}건 · 좋아요 {period['likes']['per_1000']:.1f}"
            f" · 댓글 {period['comments']['per_1000']:.1f}</small>"
        )
    return "".join(parts)


def _cases(positions, labels, comparable):
    sections = []
    content = {
        (v["shop_id"], v["observed_on"], v["purpose"], v["format"]): v
        for v in positions["content"]
        if v["persistent"] and not v["special"]
    }
    for key, heading, empty in (
        (
            "references",
            "지속적으로 반응을 얻은 참고 사례",
            "두 시기 모두 기준을 충족하고 연출 조건까지 맞는 사례가 없습니다.",
        ),
        (
            "contrasts",
            "연출이 다른 대조 사례",
            "운영 상위 후보 중 인물 등장 여부가 반대인 사례를 확인하지 못했습니다.",
        ),
    ):
        cases = []
        for item in positions[key]:
            sid = item["shop_id"]
            scope = "가격대 포함" if item["tier"] == "85" else "보조 비교"
            facts = [scope, f"운영 {_text(item['rank'])}위", labels[sid]["style"]]
            if comparable and item["audience_rank"] is not None:
                facts.append(f"관심층 겹침 {item['audience_rank']}위")
            evidence = []
            for record in item["evidence"]:
                flag = {True: "조건에 민감", False: "판정 유지", None: "추가 비교 보류"}[
                    record["sensitive"]
                ]
                purpose = _PURPOSE.get(record["purpose"], record["purpose"])
                medium = _FORMAT.get(record["format"], record["format"])
                fields = (record["observed_on"], purpose, medium, flag)
                evidence.append("<small>" + " · ".join(map(_text, fields)) + "</small>")
                match = content.get(
                    (sid, record["observed_on"], record["purpose"], record["format"])
                )
                if match:
                    evidence.append(_case_metrics(match))
            cases.append(
                f'<div class="case">{_pick(sid, labels)}<small>{" · ".join(map(_text, facts))}</small>'
                + "".join(evidence)
                + "</div>"
            )
        sections.append(
            f"<article><h3>{heading}</h3>" + ("".join(cases) or f"<p>{empty}</p>") + "</article>"
        )
    status = "같은 관측일·목적·형식의 게시물을 42일씩 두 구간으로 나눕니다. "
    if not positions["content"]:
        status = "분석할 게시물이 없어 지속 반응을 판정하지 않았습니다. "
    return (
        f"<section><h2>콘텐츠를 비교할 때</h2><p>{status}"
        "좋아요와 댓글의 팔로워 1천 명당 중앙값이 다른 숍의 기준 이상이어야 지속 반응으로 봅니다. "
        "별도 분류한 게시물은 선정 근거에서 제외했습니다. 대조 사례는 반응과 별개로 선정합니다.</p>"
        + '<div class="columns">'
        + "".join(sections)
        + "</div></section>"
    )


def _audience(positions, labels):
    charts = []
    for field, name in (
        ("jaccard", "겹침 비율"),
        ("shared", "공통 계정 수"),
        ("adjusted", "참여 폭 보정"),
    ):
        items = []
        for record in positions["audience"][field]:
            score = record["score"]
            value = (
                _pct(score)
                if field == "jaccard"
                else f"{score:,.2f}"
                if field == "adjusted"
                else f"{score:,}"
            )
            items.append(
                f"<li><span>{_text(record['rank'])}</span>{_pick(record['shop_id'], labels)}<b>{value}</b></li>"
            )
        charts.append(f"<article><h3>{name}</h3><ol>{''.join(items)}</ol></article>")
    if not any(positions["audience"].values()):
        charts = ["<p>기준 브랜드와 함께 관측한 숍이 없어 관심층 순위를 보류했습니다.</p>"]
    correlations = []
    for code, row in positions["correlations"].items():
        if row["rho"] is None:
            summary = (
                "비교할 쌍 부족" if row["reason"] == "too_few_pairs" else "한 지표가 모두 같은 값"
            )
        else:
            summary = f"ρ = {row['rho']:.3f}"
        correlations.append(f"{_CHANNEL[code]} {_text(row['n'])}쌍 · {summary}")
    overlap = positions["sensitivity"].get("shared_vs_adjusted")
    note = ""
    if overlap and overlap["union"]:
        note = (
            f"보정 전후 상위 후보 {len(overlap['union'])}곳 중 "
            f"{len(overlap['intersection'])}곳이 두 목록에 모두 들었습니다."
        )
    return (
        "<section><h2>기준 브랜드와 겹치는 관심층</h2>"
        "<p>겹침 비율은 두 곳 중 한 곳 이상을 팔로우한 계정에서 두 곳 모두를 팔로우한 비중입니다. "
        "두 곳 이상을 팔로우한 계정마다 모든 쌍에 나눠 주는 가중치의 합을 1로 맞췄습니다. "
        + note
        + '</p><div class="columns">'
        + "".join(charts)
        + "</div>"
        + "<h3>장르 유사도와 팔로우 유사도의 순위 상관</h3><p>"
        + "<br>".join(correlations)
        + "</p></section>"
    )


def _diagnostics(info):
    items = []
    for cut, data in info["thresholds"].items():
        reason = _REASONS.get(data["reason"], "안정성 기준 통과")
        sizes = " · ".join(map(str, data["components"])) or "없음"
        stability = " / ".join(map(_pct, data["stability"])) or "미실시"
        failures = " ".join(
            f"{n}회 {_REASONS.get(why, '계산 보류')}" for why, n in data["failures"].items()
        )
        items.append(
            f"<article><h3>공통 계정 {_text(cut)}개 이상</h3>"
            f"<b>{reason}</b><small>연결 {_text(data['edges'])}쌍 · 고립 {len(data['isolates'])}곳</small>"
            f"<small>연결 성분별 숍 수 {_text(sizes)}</small>"
            f"<small>재표집 {_text(data['bootstrap_runs'])}회 · {stability}</small>"
            f"<small>{_text(failures)}</small></article>"
        )
    return (
        "<details><summary>연결 기준과 재표집 결과</summary>"
        f"<p>관측 {info['rows_total']:,}행 중 군집 분석에 {info['rows_used']:,}행을 사용했습니다. "
        f"제외 {info['excluded_rows']:,}행입니다. "
        "공통 계정 2개 이상을 기본으로 삼고, 각 군집이 다시 나타나는 평균 일치도를 확인합니다. "
        "분할 실패는 0으로 반영합니다. 화면에서 선을 걸러도 이 분석은 바뀌지 않습니다.</p>"
        + '<div class="columns">'
        + "".join(items)
        + "</div></details>"
    )


def _payload(result):
    route = result["route"]
    profiles = result.get("measurements", {}).get("profiles", {})
    labels = {s["shop_id"]: _label(s, profiles.get(s["shop_id"], {})) for s in result["shops"]}
    target = result["target"]
    if target not in labels or len(labels) != len(result["shops"]):
        raise ValueError("expected unique shops and a known target")
    info = result["cluster"]
    if info["route"] != route or route not in _ROUTES:
        raise ValueError("report and cluster routes differ")
    comparable = route in ("C", "D") and info["rows_used"] > 0
    links = []
    roster = set()
    if route != "A":
        for row in result["pairs"]:
            a, b, n = row["a"], row["b"], row["shared"]
            if a not in labels or b not in labels or a == b or type(n) is not int or n < 0:
                raise ValueError("invalid aggregate link")
            roster.update((a, b))
            if n:
                links.append((a, b, n, row.get("jaccard") if comparable else None))
    groups = info["groups"] if comparable and info["status"] == "ok" else []
    if groups and (not links or any(k not in roster for group in groups for k in group)):
        raise ValueError("group membership lacks network evidence")
    return {
        "labels": labels,
        "target": target,
        "comparable": comparable,
        "links": links,
        "groups": groups,
        "roster": sorted(roster),
    }


def render_study(result: dict) -> str:
    """Render a reviewed study result. No raw observations, source keys or input scripts."""
    payload = _payload(result)
    route = result["route"]
    positions = result["positioning"]
    info = result["cluster"]
    labels, target = payload["labels"], payload["target"]
    if type(result["synthetic"]) is not bool:
        raise ValueError("expected explicit synthetic flag")
    badge = "합성 예제 · 가상 자료" if result["synthetic"] else "내부 검토용 · 외부 공유 전 확인"
    target_label = _text(labels[target]["name"])
    comparable, groups, links = payload["comparable"], payload["groups"], payload["links"]
    route_note = {
        "A": "영업 형태와 상품 구성을 비교합니다. 팔로우 자료가 없어 관심층과 군집은 표시하지 않습니다.",
        "B": "두 숍에 공통으로 확인된 계정 수만 표시합니다. 목록에서 보이지 않는 관계는 미확인으로 남겨 둡니다.",
        "C": "같은 기준시점의 완전 명부로 분류된 자료입니다. 입력 범위에서 확인된 관계만 표시합니다.",
        "D": "같은 숍 목록을 적용한 고정 표본입니다. 관심층 비교에는 모든 숍의 관계가 확인된 행만 사용합니다.",
    }[route]
    day = _text(result.get("as_of") or "미지정")
    profile = result.get("measurements", {}).get("profiles", {}).get(target, {})
    kind = "기획 브랜드" if profile.get("planned") else "기준 브랜드"
    summary = (
        f"<header><span>{badge}</span><span>관측 경로 {route} · {_ROUTES[route]}</span></header>"
        f"<h1>국내 빈티지 숍 포지셔닝</h1>"
        f"<p>{kind} <b>{target_label}</b> · 기준일 {day}<br>{route_note}</p>"
        '<div class="summary">'
    )
    for label, value in (
        ("비교 목록", f"{len(labels):,}곳"),
        ("공통 계정이 있는 쌍", f"{len(links):,}쌍" if payload["roster"] else "미확인"),
        ("안정 군집", f"{len(groups)}개" if groups else "보류"),
        ("참고 사례", f"{len(positions['references']):,}곳"),
    ):
        summary += f"<div><small>{label}</small><strong>{value}</strong></div>"
    summary += "</div>"
    title = "공동 팔로우 연결망" if links else "판매처 탐색"
    reason = _REASONS.get(info["reason"], "군집 근거가 충분하지 않습니다.")
    note = f"군집 판정 보류 · {reason}"
    if groups:
        note = "색상은 군집을, 원의 테두리는 선택한 숍을 표시합니다. 군집별 재표집 일치도는 아래와 같습니다."
    legend = ""
    for i, g in enumerate(groups):
        condition = " · 조건에 민감" if info["sensitive"][i] else ""
        legend += (
            f'<span><i class="g{i}"></i>군집 {i + 1} · {len(g)}곳 · '
            f"{_pct(info['stability'][i])}{condition}</span>"
        )
    if groups and info["isolates"]:
        legend += f"<span><i></i>고립 {len(info['isolates'])}곳</span>"
    coverage = result.get("coverage")
    if coverage and route != "A":
        known = f"관측 {coverage['rows']:,}행 · 미확인 {coverage['missing']:,}칸"
        if comparable:
            known += f" · 공통 표본 {coverage['common_rows']:,}행"
        note += f"<small>{known}</small>"
    tools = ""
    if links:
        tools = (
            '<label>공통 계정 <select id="cut">'
            '<option value="1">1개 이상</option><option value="2">2개 이상</option>'
            '<option value="5">5개 이상</option></select></label>'
            '<label><input type="checkbox" id="only"> 선택한 숍의 연결만</label>'
        )
    figure = (
        '<div class="map"><canvas id="map" aria-label="숍 사이의 공동 팔로우. 선택 목록으로도 탐색할 수 있습니다."></canvas>'
        '<div class="zoom"><button id="minus" aria-label="축소">−</button>'
        '<button id="fit">전체</button><button id="plus" aria-label="확대">+</button></div></div>'
        '<small id="caption"></small><small>점 사이의 거리에 정량적 의미는 없습니다. '
        "선은 두 숍의 공통 계정을 나타냅니다. 점을 누르거나 지도를 끌어 보세요.</small>"
        if links
        else '<div id="directory" class="scroll"></div>'
    )
    explore = (
        f'<section id="explore"><h2>{title}</h2><p>{note}</p><div id="legend">{legend}</div>'
        '<div class="tools"><label>검색 <input id="query" type="search" placeholder="이름 또는 장르"></label>'
        '<label>판매처 <select id="shop"></select></label>'
        + tools
        + '<button id="reset">초기화</button></div>'
        '<div class="split"><div>' + figure + "</div>"
        '<aside><div id="detail" aria-live="polite"></div><div class="scroll" id="related"></div></aside></div>'
        + (_diagnostics(info) if route in ("C", "D") else "")
        + "</section>"
    )
    data = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    data = data.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    digest = b64encode(sha256(_SCRIPT.encode()).digest()).decode()
    policy = (
        f"default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; "
        "base-uri 'none'; form-action 'none'"
    )
    return (
        '<!doctype html><html lang="ko"><head><meta charset="utf-8">'
        f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{target_label} · 빈티지 숍 포지셔닝</title><style>{_CSS}</style></head>"
        "<body><main>"
        + summary
        + explore
        + _candidates(positions, labels)
        + _cases(positions, labels, comparable)
        + (_audience(positions, labels) if comparable else "")
        + "<footer>선택한 숍을 바꿔도 순위의 기준 브랜드는 유지됩니다. "
        "함께 팔로우하는 계정 수는 구매나 매출을 의미하지 않습니다.</footer>"
        f'</main><script id="study" type="application/json">{data}</script>'
        f"<script>{_SCRIPT}</script></body></html>"
    )


_CSS = """
:root{--ink:#143636;--accent:#076257;--muted:#486865;--rule:#c8d6cf;--paper:#faf9f4}
*{box-sizing:border-box;min-width:0}body{margin:0;color:var(--ink);background:var(--paper);
font:16px/1.62 system-ui,"Malgun Gothic",sans-serif;font-variant-numeric:tabular-nums;
word-break:keep-all;overflow-wrap:anywhere}
main{max-width:1190px;padding:28px clamp(14px,4vw,48px) 54px;margin:auto}
header,.tools,#legend,.summary{display:flex;align-items:center;flex-wrap:wrap;gap:14px}
header{justify-content:space-between;font-size:14px;font-weight:650}
header span:first-child{color:#954822}h1,h2,h3{letter-spacing:-.035em;line-height:1.3}
h1{font-size:clamp(28px,4.2vw,48px);margin:20px 0 8px}h2{font-size:24px;margin:0 0 7px}
h3{font-size:18px;margin:16px 0 8px}p{margin:4px 0 12px;max-width:910px;color:var(--muted)}
small,footer{color:var(--muted);font-size:14px;display:block}
.summary{margin-top:22px;border-block:2px solid var(--ink);padding:18px 0}
.summary div{flex:1 1 130px}.summary strong{display:block;font-size:26px;margin-top:2px}
section,footer{padding:24px 0;border-bottom:1px solid var(--rule)}
button,select,input{font:inherit;color:inherit;border:1px solid #a1bcb4;border-radius:6px;
background:#fff;padding:7px 11px;max-width:100%}
button,select,summary,input[type=checkbox]{cursor:pointer}button:hover,.pick:hover{background:#deeee5}
:focus-visible{outline:3px solid #b15a30;outline-offset:2px}
button{overflow-wrap:anywhere}.tools{margin:14px 0;gap:9px 16px;font-size:14px}
label{display:flex;align-items:center;gap:7px}label select,label input{max-width:16em}
input[type=checkbox]{accent-color:var(--accent);width:18px;height:18px}#query{width:13em}
#legend{margin:12px 0;font-size:14px}i{display:inline-block;width:.8em;height:.8em;
background:#798583;border-radius:100%;margin-right:5px}
.g0{background:#087766}.g1{background:#ad4628}.g2{background:#485d9a}
.g3{background:#815386}.g4{background:#a07320}.g5{background:#206c90}
.columns,.split{display:grid;gap:24px;grid-template-columns:repeat(auto-fit,minmax(min(295px,100%),1fr))}
.split{grid-template-columns:minmax(0,1.8fr) minmax(265px,1fr)}
.map{position:relative;background:#eef1eb;border:1px solid var(--rule);border-radius:9px;margin-bottom:8px}
canvas{display:block;width:100%;height:clamp(320px,40vw,480px);touch-action:none;cursor:grab}
.zoom{position:absolute;right:10px;bottom:10px;display:flex;gap:4px}.zoom button{padding:5px 10px}
.scroll{max-height:375px;overflow:auto;scrollbar-gutter:stable}#directory{max-height:470px}
#directory .pick,#related .pick{display:block;width:100%;padding:10px;border-top:1px solid var(--rule)}
#directory .pick[aria-current=true]{background:#deeee5}
#detail{padding:14px 0;border-top:2px solid var(--ink)}#detail h3{margin:0 0 6px;font-size:21px}
.pick{color:var(--accent);background:transparent;border:none;border-radius:0;
font-weight:650;text-align:left;padding:0}
ol{list-style:none;margin:0;padding:0;max-height:510px;overflow:auto}
li{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:7px;align-items:baseline}
li,.case{border-top:1px solid var(--rule);padding:11px 0}
li span{color:var(--muted)}details{margin-top:18px}summary{font-weight:650;color:var(--accent)}
footer{border-bottom:0}article>small{margin-block:5px}
@media(max-width:750px){.split{grid-template-columns:minmax(0,1fr)}.tools label{width:100%}
.tools label select,#query{flex:1;max-width:none}.summary{gap:12px 5px}
.summary div{flex-basis:46%}.summary strong{font-size:22px}.summary small{font-size:13px}
#directory{max-height:260px}.scroll{max-height:230px}header{gap:3px 10px}.columns{gap:10px}}
"""

_SCRIPT = r"""
(() => {
"use strict";
const $ = id => document.getElementById(id);
const {labels,target,links,groups,roster,comparable}=JSON.parse($("study").textContent);
const ids=Object.keys(labels), picker=$("shop"), query=$("query"), canvas=$("map");
const defaultCut=comparable && links.some(edge=>edge[2]>=2)?2:1;
const colors=["#087766","#ad4628","#485d9a","#815386","#a07320","#206c90"];
const member = new Map(groups.flatMap((g,i)=>g.map(id=>[id,i])));
const info=id=>[labels[id].channel,labels[id].tags,labels[id].price,labels[id].style].join(" · ");
let center=target, cut=defaultCut, edges=[], highlighted=[], points=[], scale=1, dx=0, dy=0;
function line(root,tag,text){
  const child=document.createElement(tag);
  child.textContent=text;
  root.append(child);
  return child;
}
function choice(root,id,note){
  const node=line(root,"button",labels[id].name);
  node.className="pick"; node.dataset.shop=id;
  if(id===center)node.setAttribute("aria-current","true");
  line(node,"small",note);
}
function filter(){
  const s=query.value.trim().toLowerCase();
  const matches=ids.filter(i=>(labels[i].name+" "+i+" "+info(i)).toLowerCase().includes(s));
  picker.replaceChildren();
  if(!matches.length)picker.add(new Option("일치하는 숍 없음",""));
  for (const id of matches)picker.add(new Option(labels[id].name+" · "+id,id));
  if(matches.includes(center)) picker.value=center;
  if(!canvas){
    $("directory").replaceChildren();
    for (const id of matches)choice($("directory"),id,info(id));
    if(!matches.length)line($("directory"),"p","다른 검색어를 입력해 주세요.");
  }
  return matches;
}
function show(){
  const box=$("detail"), list=$("related"); box.replaceChildren(); list.replaceChildren();
  line(box,"h3",labels[center].name);
  line(box,"small",info(center));
  if(labels[center].summary)line(box,"small",labels[center].summary);
  if(member.has(center))line(box,"b","군집 "+(member.get(center)+1));
  if(!canvas){
    line(box,"p","표시할 공동 팔로우 연결이 없습니다.");
    return;
  }
  if(roster.length>0 && !roster.includes(center))line(box,"small","이 숍과의 관계는 미확인입니다.");
  cut=Number($("cut").value);
  const one=$("only").checked;
  edges=links.filter(([a,b,n])=>n>=cut && (!one||a===center||b===center));
  highlighted=edges.filter(([a,b])=>a===center||b===center);
  if(comparable)highlighted.sort((a,b)=>b[2]-a[2]);
  for(const [a,b,n,j] of highlighted){
    const ratio=comparable && j!==null?" · 겹침 "+(j*100).toFixed(1)+"%":"";
    choice(list,a===center?b:a,"공통 계정 "+n.toLocaleString("ko-KR")+"개"+ratio);
  }
  if(roster.includes(center))line(box,"small","선택한 숍과 연결된 곳 "+highlighted.length+"곳");
  $("caption").textContent="표시된 숍 "+roster.length+"곳 중 "+edges.length+"쌍의 연결을 표시합니다.";
  if(!highlighted.length)line(list,"p","현재 조건에서 확인한 연결이 없습니다.");
  paint();
}
function select(id,scroll=false){
  center=id;query.value="";filter();scale=1;dx=0;dy=0;show();
  if(scroll)$("explore").scrollIntoView({block:"start"});
}
document.addEventListener("click",e=>{
  const button=e.target.closest("button[data-shop]");
  if(button) select(button.dataset.shop,!button.closest("#explore"));
});
picker.onchange=()=>{if(picker.value)select(picker.value)};
query.oninput=()=>{
  const matches=filter();
  if(matches.length && !matches.includes(center)) {
    center=matches[0];scale=1;dx=0;dy=0;filter();show();
  }
};
function reset(){
  if(canvas){$("cut").value=String(defaultCut);$("only").checked=false}
  select(target)
}
$("reset").onclick=reset;
function paint(){
  if(!canvas)return;
  const ctx=canvas.getContext("2d"), w=canvas.clientWidth,h=canvas.clientHeight;
  const resolution=Math.min(2,window.devicePixelRatio||1);
  canvas.width=Math.round(w*resolution);canvas.height=Math.round(h*resolution);
  ctx.scale(resolution,resolution);
  const outer=Math.min(w-38,h-58)/2*scale, cx=w/2+dx, cy=(h-26)/2+dy;
  const ungrouped=roster.filter(id=>!member.has(id));
  const clusters=ungrouped.length?[...groups,ungrouped]:groups;
  const locations=new Map(), angle=Math.PI*2;
  clusters.forEach((items,i)=>{
    const n=clusters.length;
    const ring=n===1?0:n===2?0.54:0.69;
    const radius=n===1?0.90:n===2?0.44:0.30;
    const phi=angle*i/n+(n===2 && w>=h?Math.PI: -Math.PI/2);
    const ox=cx+Math.cos(phi)*outer*ring, oy=cy+Math.sin(phi)*outer*ring;
    items.forEach((id,j)=>{
      const spiral=items.length>14;
      const a=spiral?j*2.399963:angle*j/items.length-Math.PI/2;
      const r=items.length===1?0:outer*radius*(spiral?Math.sqrt((j+1)/items.length):1);
      locations.set(id,[ox+Math.cos(a)*r,oy+Math.sin(a)*r]);
    });
  });
  const size=Math.max(3,Math.min(11,outer/Math.sqrt(roster.length)/3.5));
  points=Array.from(locations,([id,[x,y]])=>({id,x,y}));
  const near=new Set(highlighted.flatMap(([a,b])=>[a,b]));
  for(const active of [false,true]){
    ctx.strokeStyle=active?"#176757":"#9baead";
    ctx.globalAlpha=active?0.76:Math.min(0.56,Math.max(.08,24/Math.max(1,edges.length)));
    ctx.lineWidth=active?1.9:1;
    ctx.beginPath();
    for(const [a,b] of active?highlighted:edges){
      if(!active && (a===center || b===center))continue;
      ctx.moveTo(...locations.get(a));ctx.lineTo(...locations.get(b));
    }
    ctx.stroke();
  }
  ctx.globalAlpha=1;
  for(const {id,x,y} of points){
    ctx.beginPath();ctx.arc(x,y,size,0,angle);
    ctx.fillStyle=member.has(id)?colors[member.get(id)]:groups.length?"#798583":"#197365";
    ctx.fill();ctx.strokeStyle="white";ctx.lineWidth=1.5;ctx.stroke();
    if(id===center){
      ctx.beginPath();ctx.arc(x,y,size+3,0,angle);ctx.strokeStyle="#142d31";ctx.lineWidth=2.6;ctx.stroke();
    }
  }
  const textBoxes=[];
  const order=id=>id===center?0:near.has(id)?1:2;
  ctx.font="600 13px system-ui,sans-serif";ctx.textAlign="center";
  for(const {id,x,y} of points.slice().sort((a,b)=>order(a.id)-order(b.id))){
    if(id!==center && roster.length>70*scale)continue;
    let name=labels[id].name;
    if(Array.from(name).length>12)name=Array.from(name).slice(0,11).join("")+"…";
    const half=ctx.measureText(name).width/2+5;
    const tx=Math.min(w-half,Math.max(half,x)),ty=y+size+17;
    if(x<0||y<0||x>w||y>h||ty>h)continue;
    if(textBoxes.some(([a,b,c])=>Math.abs(a-tx)<half+c&&Math.abs(b-ty)<19))continue;
    textBoxes.push([tx,ty,half]);
    ctx.fillStyle=id===center?"#143636":"#faf9f4ed";ctx.fillRect(tx-half,ty-13,2*half,19);
    ctx.fillStyle=id===center?"white":"#143636";ctx.fillText(name,tx,ty);
  }
}
if(canvas){
  $("cut").onchange=$("only").onchange=show;
  const zoom=factor=>{const next=Math.max(1,Math.min(12,scale*factor));
    dx*=next/scale;dy*=next/scale;scale=next;paint()};
  $("plus").onclick=()=>zoom(1.4);$("minus").onclick=()=>zoom(1/1.4);
  $("fit").onclick=()=>{scale=1;dx=0;dy=0;paint()};
  let start=null;
  canvas.onpointerdown=e=>{
    start=[e.clientX,e.clientY,dx,dy];canvas.setPointerCapture(e.pointerId);
  };
  function findNode(e){
    const bounds=canvas.getBoundingClientRect();
    let closest=null,min=16;
    for(const p of points) {
      const d=Math.hypot(p.x-e.clientX+bounds.left,p.y-e.clientY+bounds.top);
      if(d<min){closest=p.id;min=d}
    }
    return closest;
  }
  canvas.onpointermove=e=>{
    if(start){
      dx=start[2]+e.clientX-start[0];dy=start[3]+e.clientY-start[1];paint();
    }else{
      const id=findNode(e);canvas.title=id?labels[id].name:"";
    }
  };
  canvas.onpointerup=e=>{
    if(start&&Math.hypot(start[0]-e.clientX,start[1]-e.clientY)<5){
      const id=findNode(e);
      if(id){center=id;query.value="";filter();show()}
    }
    start=null;
  };
  canvas.onpointercancel=()=>{start=null};
  window.addEventListener("resize",paint);
}
reset();
})();
"""
