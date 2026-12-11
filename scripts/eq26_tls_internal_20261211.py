# -*- coding: utf-8 -*-
"""개정안 2판 제26조 사유의 지상라이다 서술을 고친다. 지상라이다 지침은 공간정보품질관리원 내부 지침임.

근거: 연구책임자 확인(2026-12-11) — 「지상라이다 측량 작업 및 성과에 관한 지침」은 공간정보품질관리원 내부지침.
제26조제1항제2호는 「이 규정 또는 국토지리정보원장이 고시한 규정이나 지침」만 근거로 삼으므로 그 지침은 근거가 되지 아니함.
본문은 고치지 아니한다.
사용:  python scripts/eq26_tls_internal_20261211.py [--write]   이미 고쳐졌으면 멈춘다.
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
o1, n1 = "성능기준의 고시가 확인되지 아니한 지상라이다", "고시된 성능기준이 없는 지상라이다"
o2 = ("* 지상라이다는 「지상라이다 측량 작업 및 성과에 관한 지침」의 고시가 2026-12-06 현재 국토지리정보원 법령정보 게시판"
      "(2025년부터 2026년까지 게시물 34건)에서 확인되지 아니하므로, 그 지침이 고시되기 전까지는 동등성 인정 대상이 됨. "
      "지침이 고시되어 성능기준과 검정 방법을 정하면 따로 고치지 않아도 제2호에 들어감.")
n2 = ("* 「지상라이다 측량 작업 및 성과에 관한 지침」은 공간정보품질관리원의 내부 지침이며 국토지리정보원장이 고시한 규정이나 지침이 아님"
      "(2026-12-11 연구책임자 확인). 그러므로 제2호의 근거가 되지 아니하고 지상라이다는 동등성 인정 대상이 됨. "
      "국토지리정보원장이 지상라이다의 성능기준과 성능 확인 방법을 고시하면 따로 고치지 않아도 제2호에 들어감.")
if n2 in a["reason"]:
    raise SystemExit("이미 고쳐진 자료임")
assert a["reason"].count(o1) == 2 and a["reason"].count(o2) == 1
a["reason"] = a["reason"].replace(o1, n1).replace(o2, n2)
print("고친 곳 3")
if "--write" in sys.argv:
    io.open(path, "w", encoding="utf-8", newline="").write(json.dumps(D, ensure_ascii=False))
    print("씀:", path)
