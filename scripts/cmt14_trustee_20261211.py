# -*- coding: utf-8 -*-
"""개정안 2판 제14조 사유에 측량성과 심사수탁기관 지정 근거를 적고 위탁 범위를 원문대로 고친다.

근거: 국토지리정보원 공고 제2024-345호(2024. 11. 20.) 측량성과 심사수탁기관 지정 공고,
시행령 제104조제1항(2026-12-11 국가법령정보센터 확인. 제1호, 제1호의2, 제2호).
본문 제14항은 시행령 제104조제1항을 인용하므로 고치지 아니한다.
사용:  python scripts/cmt14_trustee_20261211.py [--write]   이미 고쳐졌으면 멈춘다.
"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8")
path = "data/draft2025.json"
D = json.loads(io.open(path, encoding="utf-8").read())


def walk(ns):
    for c in ns:
        yield c
        yield from walk(c.get("children") or [])


a = [c for c in walk(D["next"][0]["tree"]) if c.get("id") == "a16"]
assert len(a) == 1 and a[0]["no"] == 14 and a[0]["title"] == "기술검토위원회 구성 및 운영"
a = a[0]
old1 = "측량성과 심사수탁기관에 맡기는 일은 지도등 간행 심사와 공공측량성과 심사에 한정되므로"
new1 = "측량성과 심사수탁기관에 맡기는 일은 지도등의 간행 심사, 정밀도로지도의 간행 심사, 공공측량성과의 심사에 한정되므로"
anchor = new1 + ", 특례와 성능 입증 검토는 의결 권한이 아닌 운영 사무만 맡길 수 있음."
add = ("\n* 국토지리정보원 공고 제2024-345호(2024. 11. 20.) — 법 제105조제2항과 시행령 제104조제3항에 따라 "
       "공간정보품질관리원을 측량성과 심사수탁기관으로 지정함. 지정 기간은 2025. 1. 1.부터 2029. 12. 31.까지이며, "
       "지정이 기간을 정하여 이루어지므로 본문은 기관 이름 대신 시행령 제104조제1항의 측량성과 심사수탁기관으로 적음.")
if "공고 제2024-345호" in a["reason"]:
    raise SystemExit("이미 고쳐진 자료임")
assert a["reason"].count(old1) == 1
a["reason"] = a["reason"].replace(old1, new1)
assert a["reason"].count(anchor) == 1
a["reason"] = a["reason"].replace(anchor, anchor + add)
print("고친 곳 2 (위탁 범위, 지정 공고 근거)")
if "--write" in sys.argv:
    io.open(path, "w", encoding="utf-8", newline="").write(json.dumps(D, ensure_ascii=False))
    print("씀:", path)
