"""Offline shop-level network report. Never serialize person-level observations."""

import json

from .analysis import PairResult
from .position import PeerResult


def render(
    shops: list[dict[str, str]],
    pairs: list[PairResult],
    ranking: list[PeerResult],
    *,
    target: str,
    synthetic: bool,
    threshold: int = 1,
) -> str:
    """Return an offline report with a fixed peer ranking and refocusable graph.

    Only shop ordinals and aggregate statistics are needed for the private view.
    This display precaution does not anonymize a network for publication.
    """
    index = {shop["shop_id"]: i for i, shop in enumerate(shops)}
    if shops and target not in index:
        raise ValueError("target shop ID is missing")
    labels = [shop["name"] if synthetic else f"숍 {i + 1:03d}" for i, shop in enumerate(shops)]
    payload = {
        "labels": labels,
        "initial": threshold,
        "target": index.get(target),
        "pairs": [
            [index[p["a"]], index[p["b"]], p["shared"], p["comparable"], p["qualifies"]]
            for p in pairs
        ],
        "peers": [[index[p["shop_id"]], p["score"], p["coverage"]] for p in ranking],
    }
    encoded = json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    for char, escape in (("<", r"\u003c"), (">", r"\u003e"), ("&", r"\u0026")):
        encoded = encoded.replace(char, escape)
    badge = "합성 예제" if synthetic else "내부 검토용"
    return _PAGE.replace("__BADGE__", badge).replace("__DATA__", encoded)


_PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>빈티지 숍 연결망 · __BADGE__</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f8f7f2;color:#182d35;font:15px/1.55 system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}
main{max-width:1120px;margin:auto;padding:30px 4vw}
header,.tools,.split{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
header{border-bottom:2px solid;padding-bottom:16px}
h1,h2,p{margin:0}h1{font:600 clamp(25px,4vw,40px)/1.2 system-ui;letter-spacing:-.05em}
h2{font-size:20px;line-height:1.3;margin:8px 0}
strong{color:#963611;background:#f8e5d8;padding:5px 14px;border-radius:3px}
p,small{color:#516269}p{margin:12px 0}small{display:block;font-size:13px}
.tools{border-block:1px solid #ccd4ce;padding:13px 0}
button,select,input{font:inherit;cursor:pointer;max-width:100%;accent-color:#0c6d65}
select,button{border:1px solid #bacbc6;padding:7px 12px;color:inherit;background:white;border-radius:5px}
label{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
select{max-width:min(76vw,260px)}
.grid{display:grid;grid-template-columns:1.4fr 1fr;gap:22px;margin:18px 0}
svg{display:block;width:100%;background:#edf1ed;border-radius:8px}
svg text{fill:#153136;font-weight:600;text-anchor:middle;font-size:16px}
svg g{cursor:pointer}
svg g:focus circle,svg g:hover circle{stroke:#dd602b;stroke-width:5}
#tip{color:#08554e;font-size:14px;min-height:2em;margin:5px 0}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{text-align:right;padding:9px 3px;border-bottom:1px solid #d7dfdb}
th{font-size:13px;color:#52645e}td:first-child,th:first-child{text-align:left}
td button{padding:2px 0;color:#05675d;background:none;border:0;text-align:left;text-decoration:underline;text-underline-offset:4px}
tr:hover{background:#eaf0e9}.scroll{max-height:440px;overflow:auto}
th{position:sticky;top:0;background:#f8f7f2}
section{border-top:1px solid #899b96;padding:15px 0}
@media(max-width:780px){.grid{grid-template-columns:1fr}main{padding:16px}.tools{gap:9px}}
</style></head><body><main>
<header><h1>빈티지 숍 연결망</h1><strong>__BADGE__</strong></header>
<p>두 숍을 모두 팔로우한 인원을 셌습니다. 비교 인원은 두 숍에 대한 팔로우 여부를 모두 확인한 사람입니다. 확인하지 못한 관계는 계산에서 제외했습니다.</p>
<div class="tools">
<label>중심 숍 <select id="focus"></select></label>
<label>최소 공통 인원 <input type="range" id="threshold" min="1" value="1" max="1"><output for="threshold" id="cut"></output></label>
<button id="reset" type="button">처음으로</button></div>
<div class="grid">
<div><svg id="map" viewBox="0 0 640 640" role="group" aria-label="공통 팔로워 연결망"></svg>
<p id="tip" aria-live="polite"></p>
<small>실선은 중심 숍과의 연결, 점선은 주변 숍 사이의 연결입니다. 공통 인원이 많을수록 선이 굵습니다. 점 사이의 거리는 의미가 없습니다.</small></div>
<div><h2 id="title"></h2><small id="note"></small>
<div class="scroll"><table aria-label="중심 숍과의 공통 인원"><thead>
<tr><th>상대 숍</th><th>공통 인원</th><th>비교 인원</th></tr></thead><tbody id="counts"></tbody></table></div>
<p id="empty"></p></div>
</div>
<section><h2 id="rankTitle">운영 특성이 가까운 숍</h2>
<p>장르 40%, 판매 채널 30%, 가격대 15%, 인물 없는 사진 여부 15%로 비교했습니다. 양쪽에서 확인된 항목의 가중치 합이 70% 이상이고 장르가 확인된 숍만 표시합니다.</p>
<div class="scroll"><table aria-label="운영 특성 유사도"><thead><tr><th>숍</th><th>유사도</th><th>비교 가능 범위</th></tr></thead><tbody id="peers"></tbody></table></div>
<p id="noPeers"></p><small>지도에서 중심을 바꿔도 순위의 기준 숍은 고정됩니다. 공통 인원이나 운영 특성만으로 매출, 구매 의도 또는 선호도를 판단할 수 없습니다.</small>
</section></main>
<script id="dataset" type="application/json">__DATA__</script>
<script>
(() => {
"use strict";
const el = id => document.getElementById(id);
const {labels, target, pairs, peers, initial} = JSON.parse(el("dataset").textContent);
const map = el("map"), picker = el("focus"), slider = el("threshold");
const count = n => n.toLocaleString("ko-KR") + "명";
const percent = n => (n * 100).toFixed(1) + "%";
const links = pairs.filter(p => p[2] > 0);
const max = links.reduce((m,p) => Math.max(m, p[2]), initial);
slider.max = max;
slider.value = initial;
slider.disabled = max === 1;
const brief = s => Array.from(s).length > 6 ? Array.from(s).slice(0,5).join("") + "…" : s;
const svgPart = (root, tag, attrs, text) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key,val] of Object.entries(attrs)) node.setAttribute(key, val);
  if (text !== undefined) node.textContent = text;
  root.append(node);
  return node;
};
function tableRow(body,id,first,second) {
  const row = el(body).insertRow();
  const button = document.createElement("button");
  button.textContent = labels[id];
  button.onclick = () => {draw(id); picker.focus();};
  row.insertCell().append(button);
  row.insertCell().textContent = first;
  row.insertCell().textContent = second;
}
function draw(center) {
  picker.value = center;
  const threshold = Number(slider.value);
  el("cut").textContent = count(threshold);
  map.replaceChildren();
  el("counts").replaceChildren();
  el("title").textContent = labels[center] + " · 공동 팔로우";
  const related = links.filter(([a,b,n]) => (a === center || b === center) && n >= threshold)
    .map(([a,b,n,d]) => ({id:a === center ? b : a,n,d}))
    .sort((p,q) => q.n - p.n || p.id - q.id);
  const visible = related.slice(0,12);
  el("note").textContent = "필터를 통과한 " + related.length + "곳 중 지도에 " + visible.length
    + "곳 표시" + (related.length > 12 ? " · 공통 인원순 상위 12곳" : "");
  el("empty").textContent = related.length ? "" : "현재 조건을 충족하는 연결이 없습니다.";
  related.forEach(p => tableRow("counts", p.id, count(p.n), count(p.d)));
  const points = new Map([[center,[320,320]]]);
  visible.forEach(({id},i) => {
    const angle = i * 2 * Math.PI / visible.length - Math.PI / 2;
    points.set(id, [320 + Math.cos(angle)*232, 320 + Math.sin(angle)*232]);
  });
  const hint = "숍을 선택해 중심을 바꾸거나 선 위에 마우스를 올려 인원을 확인하세요.";
  el("tip").textContent = hint;
  function hover(node,details) {
    svgPart(node,"title",{},details);
    node.onmouseenter = node.onfocus = () => {el("tip").textContent = details;};
    node.onmouseleave = node.onblur = () => {el("tip").textContent = hint;};
  }
  for (const direct of [false,true]) {
    for (const [a,b,n,d] of links) {
      if (n < threshold || !points.has(a) || !points.has(b) || direct !== (a===center || b===center)) continue;
      const [x1,y1] = points.get(a), [x2,y2] = points.get(b);
      const line = svgPart(map,"line",{x1,y1,x2,y2,stroke:direct?"#168276":"#75838c",
        "stroke-width":1.4 + 6*n/max, "stroke-dasharray":direct?"none":"5 6",
        opacity:direct?0.85:0.44});
      hover(line,labels[a]+" · "+labels[b]+" — 공통 "+count(n)+" / 비교 "+count(d));
    }
  }
  for (const [id,[x,y]] of points) {
    const isCenter = id === center;
    const datum = visible.find(p=>p.id===id);
    const details = isCenter ? labels[id] : labels[id]+" — 공통 "+count(datum.n)+" / 비교 "+count(datum.d);
    const g = svgPart(map,"g",{role:"button",tabindex:0,"aria-label":details});
    svgPart(g,"circle",{cx:x,cy:y,r:isCenter?60:17,fill:isCenter?"#123d39":"#fff",stroke:"#168276","stroke-width":3});
    if (!isCenter) {
      svgPart(g,"rect",{x:x-56,y:y+20,width:112,height:47,rx:5,fill:"#edf1ed"});
      svgPart(g,"text",{x,y:y+39},brief(labels[id]));
      svgPart(g,"text",{x,y:y+58},datum.n+" / "+datum.d).style.fontSize="14px";
    } else {
      svgPart(g,"text",{x,y:y+6},brief(labels[id])).style.fill="white";
    }
    hover(g,details);
    g.onclick = () => {draw(id); picker.focus();};
    g.onkeydown = ev => {if (ev.key==="Enter" || ev.key===" ") {ev.preventDefault();g.onclick();}};
  }
}
labels.forEach((label,i) => picker.add(new Option(label,i)));
if (labels.length) {
  el("rankTitle").textContent = labels[target]+" 기준 운영 특성 유사도";
  peers.forEach(([id,s,c])=>tableRow("peers", id, percent(s), percent(c)));
  if (!peers.length) el("noPeers").textContent="비교 기준을 충족한 숍이 없습니다.";
  picker.onchange = slider.oninput = () => draw(Number(picker.value));
  el("reset").onclick = () => {slider.value=initial;draw(target);};
  draw(target);
} else {
  el("title").textContent="표시할 숍이 없습니다.";
  picker.disabled = el("reset").disabled = true;
}
})();
</script></body></html>
"""
