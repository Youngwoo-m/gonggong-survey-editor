# -*- coding: utf-8 -*-
"""개정안 버전 2 제150조(준공 후 측량) 사유의 「연구책임자 판단 사항」을 「연구진 판단 사항」으로 고친다 (2026-12-14).
제90조 최종안으로 해소된 「원형 평균제곱근오차 또는 축별 값」 확인 항목도 지운다.

협의자료와 사유에 「연구책임자」라는 말을 쓰지 아니한다는 사용자 지시(2026. 12. 14.)에 따름.

기본 실행은 보기만 한다. --write 로 적용. 이미 적용되었으면 멈춘다.
"""
import json, sys, io

PATH = "data/draft2025.json"
OLD = "공공측량에 해당하는지 —— 연구책임자 판단 사항."
NEW = "공공측량에 해당하는지 —— 연구진 판단 사항."
# 2단계(같은 날): 제90조 최종안이 계산식을 정하여 해소된 확인 항목을 지운다
OLD2 = "\n* 제90조 표의 수평위치 값을 원형 평균제곱근오차로 볼지 축별 값으로 볼지와 그에 맞춘 95% 환산값."


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    write = "--write" in sys.argv
    raw = open(PATH, encoding="utf-8").read()
    d = json.loads(raw)
    hit = [n for n in walk(d["next"][0]["tree"])
           if n.get("no") == 150 and n.get("title") == "준공 후 측량" and not n.get("annexRef")]
    assert len(hit) == 1, len(hit)
    r = hit[0]["reason"]
    if NEW in r and OLD not in r and OLD2 not in r:
        print("이미 적용됨")
        return
    pairs = [(o, n) for o, n in ((OLD, NEW), (OLD2, "")) if o in r]
    for o, _n in pairs:
        assert r.count(o) == 1, ("찾지 못함", o[:30])
        print("제150조 사유:", o.strip()[:40], "->", _n or "(지움)")
    if not write:
        print("(보기만 함. --write 로 적용)")
        return
    for o, nw in pairs:
        oj = json.dumps(o, ensure_ascii=False)[1:-1]
        nj = json.dumps(nw, ensure_ascii=False)[1:-1]
        assert raw.count(oj) == 1, "원문 JSON 에서 찾지 못함"
        raw = raw.replace(oj, nj)
    json.loads(raw)
    io.open(PATH, "w", encoding="utf-8", newline="").write(raw)
    print("적용함")


if __name__ == "__main__":
    main()
