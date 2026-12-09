# -*- coding: utf-8 -*-
"""개정안 2판 제26조, 제128조 사유를 2026-12-09 2차 모의 검토 결과대로 고친다.

사용:  python scripts/eq26_review2_20261209.py [자료.json] [--write]
이미 고쳐진 자료면 멈춘다.
"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if a != "--write"]
path = args[0] if args else "data/draft2025.json"
D = json.loads(io.open(path, encoding="utf-8").read())


def walk(ns):
    for c in ns:
        yield c
        yield from walk(c.get("children") or [])


node = {c["id"]: c for c in walk(D["next"][0]["tree"])}
a26, a128 = node["n1-3-3"], node["n4-4-2"]
if "고시가 확인되지 아니한 지상라이다" in a26["reason"]:
    raise SystemExit("이미 고쳐진 자료임")
n = 0


def rep(c, old, new, cnt=1):
    global n
    assert c["reason"].count(old) == cnt, old
    c["reason"] = c["reason"].replace(old, new)
    n += cnt


rep(a26, "성능기준이 고시되지 아니한 지상라이다", "성능기준의 고시가 확인되지 아니한 지상라이다", 2)
rep(a26, "* 법이 측량기기 성능검사 제도를 두었으나 이 규정의 장비 기준이 국제 시험방법과 따로 놀아, 같은 장비를 두고 국내 기준과 국제 기준의 판정이 갈림.",
    "* 법이 측량기기 성능검사 제도를 두었으나, 성능검사 대상이 아니고 고시된 성능기준도 없는 장비는 이 규정으로 성능을 확인할 방법이 없음.")
rep(a26, "법정 성능검사 대상 기기, 성능기준과 검정 방법이 정하여진 장비, 유효기간 안의 인정 기종",
    "법정 성능검사 대상 기기, 성능기준과 성능 확인 방법이 정하여진 장비, 유효기간 안의 인정 기종")
rep(a128, "5개 항 2개 호으로 짬.", "5개 항 2개 호로 짬.")
print("고친 곳", n)
if "--write" in sys.argv:
    io.open(path, "w", encoding="utf-8", newline="").write(json.dumps(D, ensure_ascii=False))
    print("씀:", path)
