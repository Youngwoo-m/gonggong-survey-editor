# -*- coding: utf-8 -*-
"""성과심사 규정 개정안(data/draft_simsa.json)의 「공공측량 작업규정」 조 번호와
별표 번호 인용을 작업규정 개정안 2판(data/draft2025.json next[0]) 번호에 맞춘다.
2026-12-11 연구책임자 결정(성과심사 규정 인용을 이 과업에서 직접 고침)에 따른다.

2026-12-19 전수 대조 결과(작업규정을 부른 곳 98곳, 제55조 이상 조 번호 13곳):
- 제15조~제19조, 제17조제2항, 제51조제1호나목, 별표 18 제1호ㆍ제2호ㆍ제3호ㆍ제4호가목ㆍ제6호나목,
  편과 장(제1편 제2장, 제2편 제5장, 제3편 제4장, 제4편 제3장, 제5편 제6장, 제6편)은 2판과 맞음.
- 현행 편과 장(제2편 제2장, 제4편 제6장, 제4편 제7장 등)은 현행을 설명하는 자리라 그대로 둠.
- 맞지 않는 곳 셋(모두 별지와 별표의 「적는 보기」):
  1. 제191조제1항제4호(점형자료 중앙에서 관로를 끊음) — 2판에서는 제222조(지하시설물 정위치 편집)
     제4호이며 이 조는 항이 없음. 2판 제191조는 「지구계확인」임.
  2. 제194조제6항(재포장 등으로 심도가 변하면 수정) — 2판 제219조(지하시설물의 위치측량) 제6항.
     2판 제194조는 「지구계점 계산」임.
  3. 별표 7 품질요소 평가기준 — 2판 별표 7은 「편집 원도 정확도 관리표」이고,
     품질요소 평가기준은 별표 15 「성과 유형별 품질요소 평가기준」임.

사용:  python scripts/draft_simsa_cite_rev2.py          보기만 함
       python scripts/draft_simsa_cite_rev2.py --write  적용함
"""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "draft_simsa.json")
V2 = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv

# (옛 문구, 새 문구, 있어야 할 곳 수, 있는 노드)
EDITS = [
    ("작업규정 제191조제1항제4호", "작업규정 제222조제4호", None, ("ds-frm-3", "ds-frm-5", "ds-frm-6")),
    ("작업규정 제194조제6항", "작업규정 제219조제6항", None, ("ds-frm-5",)),
    ("별표 7 품질요소 평가기준", "별표 15 성과 유형별 품질요소 평가기준", 1, ("ds-anx-16",)),
]


def walk(n):
    yield n
    for c in n.get("children") or []:
        yield from walk(c)


# 2판에서 새 번호가 그 내용을 담고 있는지 먼저 확인한다
v2 = json.load(io.open(V2, encoding="utf-8"))["next"][0]
jo, annex = {}, []
for t in v2["tree"]:
    for n in walk(t):
        if n.get("level") == "조":
            jo[str(n.get("no"))] = n
    if t.get("level") == "편" and "별표" in str(t.get("title", "")):
        annex = t["children"]
assert jo["222"]["title"] == "지하시설물 정위치 편집"
assert "\n4. 관로를 입력할 때" in jo["222"]["body"] and "점형자료" in jo["222"]["body"]
assert "①" not in jo["222"]["body"], "제222조에 항이 생겼음 — 인용을 다시 볼 것"
assert jo["219"]["title"] == "지하시설물의 위치측량"
assert "⑥ 도로 재포장 등에 따라 시설물의 심도가 변할 경우" in jo["219"]["body"]
assert annex[14]["title"] == "성과 유형별 품질요소 평가기준"

raw = io.open(P, encoding="utf-8").read()
if all(old not in raw for old, *_ in EDITS):
    print("이미 적용되어 있음")
    sys.exit(0)

d = json.loads(raw)
nodes = {n["id"]: n for t in d["tree"] for n in walk(t)}
total = 0
for old, new, want, ids in EDITS:
    hits = {i: sum((nodes[i].get(f) or "").count(old) for f in ("body", "reason")) for i in ids}
    allhits = raw.count(old)
    assert allhits == sum(hits.values()), (old, allhits, hits)
    assert all(h > 0 for h in hits.values()), (old, hits)
    if want is not None:
        assert allhits == want, (old, allhits)
    for i in ids:
        for f in ("body", "reason"):
            if nodes[i].get(f):
                nodes[i][f] = nodes[i][f].replace(old, new)
    total += allhits
    print("「%s」 → 「%s」 %d곳 (%s)" % (old, new, allhits, ", ".join("%s %d" % kv for kv in hits.items())))

# 원래 파일의 줄 모양을 지키려고 문자열 자리에서 바꾼다(인용 문구에는 이스케이프할 글자가 없음)
out = raw
for old, new, *_ in EDITS:
    out = out.replace(old, new)
assert json.loads(out) == d
print("모두 %d곳" % total)
if WRITE:
    io.open(P, "w", encoding="utf-8", newline="").write(out)
    print("적용함")
else:
    print("보기만 함. 적용하려면 --write")
