# -*- coding: utf-8 -*-
"""개정안 2판 제26조 사유의 지상라이다 품셈 인용을 원문(2026 건설공사 표준품셈)으로 밝힌다.

근거: 99.참고자료/표준품셈/2026_건설공사표준품셈_원문(정오표1차반영).pdf 436쪽,
토목부문 9-3-1 지형현황('08, '25, '26년 보완) 「2. 지상라이다를 이용하여 측량하는 경우」.
사용:  python scripts/eq26_tls_pumsem2_20261211.py [--write]   이미 고쳐졌으면 멈춘다.
"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8")
path = "data/draft2025.json"
D = json.loads(io.open(path, encoding="utf-8").read())


def walk(ns):
    for c in ns:
        yield c
        yield from walk(c.get("children") or [])


a = [c for c in walk(D["next"][0]["tree"]) if c.get("id") == "n1-3-3"][0]
old = "* 지상라이다 측량의 품셈은 표준품셈 436쪽 「2. 지상라이다를 이용하여 측량하는 경우」로 고시되어 있음(2026-12-11 연구책임자 확인)."
new = ("* 지상라이다 측량의 품셈은 「2026 건설공사 표준품셈」 토목부문 9-3-1 지형현황의 "
       "「2. 지상라이다를 이용하여 측량하는 경우」(436쪽, 2026년 보완)로 정하여져 있음.")
if new in a["reason"]:
    raise SystemExit("이미 고쳐진 자료임")
assert a["reason"].count(old) == 1
a["reason"] = a["reason"].replace(old, new)
print("고친 곳 1")
if "--write" in sys.argv:
    io.open(path, "w", encoding="utf-8", newline="").write(json.dumps(D, ensure_ascii=False))
    print("씀:", path)
