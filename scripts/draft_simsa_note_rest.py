# -*- coding: utf-8 -*-
"""성과심사 규정 개정안 설명 칸의 나머지 수와 별표 서술을 지금 자료에 맞춘다(2026-12-22).

수정 조 수, 별표와 별지의 신설과 삭제 건수, 별표 본문의 상태를 고친다.
수는 적기 전에 자료에서 다시 세어 확인한다.

사용:
  python scripts/draft_simsa_note_rest.py           보기만
  python scripts/draft_simsa_note_rest.py --write   적용
"""
import collections, io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "draft_simsa.json")
PAIRS = [
    ("별표를 12건에서 17건으로 늘렸습니다 — 신설 11조 · 수정 17조.",
     "별표 5건과 별지 7건을 신설하였습니다. 조는 신설 11조, 수정 29조(자리를 함께 옮긴 26조 포함)이며, "
     "별표 17건에는 삭제하는 2건이 들어 있습니다."),
    ("신설·수정 조문은 조문안까지 적었으나 별표의 내용(수치 기준·서식)은 아직 자리표시입니다.",
     "신설, 수정 조문은 조문안까지, 신설 별표와 별지는 본문까지 적었습니다. "
     "별표 가운데 국토지리정보원장이 따로 정하도록 한 값은 비워 두었습니다."),
]

raw = io.open(PATH, encoding="utf-8").read()
doc = json.loads(raw)
if all(new in doc["note"] for _, new in PAIRS):
    sys.exit("이미 적용되어 있음")

cnt = collections.Counter()


def walk(ns, part):
    for n in ns:
        p = n["title"][:2] if n.get("level") == "편" else part
        if n.get("level") == "조":
            cnt[p, n.get("status")] += 1
            if p != "본문" and n.get("status") == "신설":
                assert len(n.get("body") or "") > 500, "본문이 없는 신설 별표: " + n["title"]
        walk(n.get("children") or [], p)


walk(doc["tree"], "본문")
want = {("본문", "신설"): 11, ("본문", "수정"): 3, ("본문", "이동·수정"): 26,
        ("별표", "신설"): 5, ("별표", "삭제"): 2, ("별지", "신설"): 7}
for k, v in want.items():
    assert cnt[k] == v, (k, cnt[k], v)
assert sum(v for (p, _), v in cnt.items() if p == "별표") == 17

out = raw
for old, new in PAIRS:
    assert out.count(old) == 1, old
    out = out.replace(old, new)
    print("   전:", old, "\n   뒤:", new)
json.loads(out)
if "--write" in sys.argv:
    io.open(PATH, "w", encoding="utf-8", newline="\n").write(out)
    print("고쳐 적음")
else:
    print("보기만 함. 적용하려면 --write")
