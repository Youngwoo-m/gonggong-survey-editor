# -*- coding: utf-8 -*-
"""개정안 2판 제26조 사유에 지상라이다 품셈의 고시 사실을 적는다.

근거: 연구책임자 확인(2026-12-11) — 표준품셈 436쪽 「2. 지상라이다를 이용하여 측량하는 경우」.
품셈은 대가 산정 기준이며 성능기준과 성능 확인 방법을 정하지 아니하므로 본문은 고치지 아니한다.
사용:  python scripts/eq26_tls_pumsem_20261211.py [--write]   이미 고쳐졌으면 멈춘다.
"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8")
path = "data/draft2025.json"
D = json.loads(io.open(path, encoding="utf-8").read())


def walk(ns):
    for c in ns:
        yield c
        yield from walk(c.get("children") or [])


a = [c for c in walk(D["next"][0]["tree"]) if c.get("id") == "n1-3-3"]
assert len(a) == 1 and a[0]["no"] == 26
a = a[0]
anchor = "지침이 고시되어 성능기준과 검정 방법을 정하면 따로 고치지 않아도 제2호에 들어감."
add = ("\n* 지상라이다 측량의 품셈은 표준품셈 436쪽 「2. 지상라이다를 이용하여 측량하는 경우」로 고시되어 있음"
       "(2026-12-11 연구책임자 확인). 품셈은 대가 산정의 기준이며 장비의 성능기준과 성능 확인 방법을 정하지 아니하므로, "
       "제2호 해당 여부는 위 지침의 고시에 따름.")
if "지상라이다를 이용하여 측량하는 경우" in a["reason"]:
    raise SystemExit("이미 고쳐진 자료임")
assert a["reason"].count(anchor) == 1
a["reason"] = a["reason"].replace(anchor, anchor + add)
print("고친 곳 1 (지상라이다 품셈 고시)")
if "--write" in sys.argv:
    io.open(path, "w", encoding="utf-8", newline="").write(json.dumps(D, ensure_ascii=False))
    print("씀:", path)
