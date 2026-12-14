# -*- coding: utf-8 -*-
"""개정안 버전 2 제150조(준공 후 측량) 사유의 「연구책임자 판단 사항」을 「연구진 판단 사항」으로 고친다 (2026-12-14).

협의자료와 사유에 「연구책임자」라는 말을 쓰지 아니한다는 사용자 지시(2026. 12. 14.)에 따름.

기본 실행은 보기만 한다. --write 로 적용. 이미 적용되었으면 멈춘다.
"""
import json, sys, io

PATH = "data/draft2025.json"
OLD = "공공측량에 해당하는지 —— 연구책임자 판단 사항."
NEW = "공공측량에 해당하는지 —— 연구진 판단 사항."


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
    if NEW in r and OLD not in r:
        print("이미 적용됨")
        return
    assert r.count(OLD) == 1, "찾지 못함"
    print("제150조 사유: 연구책임자 판단 사항 -> 연구진 판단 사항")
    if not write:
        print("(보기만 함. --write 로 적용)")
        return
    oj = json.dumps(OLD, ensure_ascii=False)[1:-1]
    nj = json.dumps(NEW, ensure_ascii=False)[1:-1]
    assert raw.count(oj) == 1, "원문 JSON 에서 찾지 못함"
    raw = raw.replace(oj, nj)
    json.loads(raw)
    io.open(PATH, "w", encoding="utf-8", newline="").write(raw)
    print("적용함")


if __name__ == "__main__":
    main()
