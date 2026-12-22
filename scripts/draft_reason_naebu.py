# -*- coding: utf-8 -*-
"""개정안 버전 2 개정 사유의 「연구진 내부 검토」를 「연구진 검토」로 바꾼다(2026-12-22).

발주처 검토자료(20261222)와 표현을 맞춘다. 드론레이저측량 장과 그 조, 별표의 사유 12곳이며
조문은 고치지 아니한다.

사용:
  python scripts/draft_reason_naebu.py           보기만
  python scripts/draft_reason_naebu.py --write   적용
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "draft2025.json")
OLD, NEW, COUNT = "연구진 내부 검토", "연구진 검토", 12

raw = io.open(PATH, encoding="utf-8").read()
if OLD not in raw:
    sys.exit("이미 적용되어 있음")
doc = json.loads(raw)
assert json.dumps(doc, ensure_ascii=False) == raw, "파일 서식이 되쓰기와 맞지 아니함"

hits = []


def walk(ns):
    for n in ns:
        r = n.get("reason")
        if isinstance(r, str) and OLD in r:
            hits.append((n.get("id"), n.get("title"), r.count(OLD)))
            n["reason"] = r.replace(OLD, NEW)
        walk(n.get("children") or [])


walk(doc["next"][0]["tree"])
for h in hits:
    print("   %s %s %d곳" % h)
out = json.dumps(doc, ensure_ascii=False)
assert sum(h[2] for h in hits) == raw.count(OLD) == COUNT, "곳 수가 맞지 아니함"
assert out == raw.replace(OLD, NEW), "사유 밖의 값이 달라짐"
if "--write" in sys.argv:
    io.open(PATH, "w", encoding="utf-8", newline="\n").write(out)
    print("%d곳 고쳐 적음" % COUNT)
else:
    print("보기만 함. 적용하려면 --write")
