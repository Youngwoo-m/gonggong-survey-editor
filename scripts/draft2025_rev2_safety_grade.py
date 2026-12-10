# -*- coding: utf-8 -*-
r"""개정안 2판(next[0]) 제239조제3항(위험등급 상향)을 판단 요소와 판단 시점을 정하는 문안으로 고친다 (2026. 12. 10.).

  검토 메모 07.연구진행\안전관리\안전관리비_위험등급_검토_20261210 의 2안을 사용자가 고름.
  등급과 요율 값은 정하지 아니하고, 상향을 검토할 환경(제240조제1항제2호부터 제6호까지)과
  착수 뒤 위험성평가(제237조) 결과에 따른 재검토만 정함.

  python scripts\draft2025_rev2_safety_grade.py            보기만
  python scripts\draft2025_rev2_safety_grade.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "data", "draft2025.json")
WRITE = "--write" in sys.argv
D = "2026. 12. 10."

FIX = [
    ("n6-1-7", "body",
     "③ 시행자는 작업 구간에 이 편에서 정하는 현장작업 환경이 포함되어 현장 위험요인이 있는 경우에는 「측량대가의 기준」 별표 2 비고 제3호에 따라 위험등급을 상향 조정할 수 있다.",
     "③ 시행자는 작업 구간에 제240조제1항제2호부터 제6호까지의 현장작업 환경이 포함되어 현장 위험요인이 있는 경우에는 「측량대가의 기준」 별표 2 비고 제3호에 따라 위험등급의 상향 조정을 검토하여야 한다. 작업 착수 뒤 제237조의 위험성평가 결과 위험이 계획보다 큰 경우에도 또한 같다."),
    ("n6-1-7", "reason",
     "* 「공공측량수행자」를 제7조제1항의 약칭 「수행자」로 고침 (2026-12-09).",
     "* 「공공측량수행자」를 제7조제1항의 약칭 「수행자」로 고침 (2026-12-09).\n"
     "* 제3항은 상향할 수 있다는 근거만 두어 어느 환경에서 상향을 검토할지 기준이 없었으므로, 검토 대상 환경을 제240조제1항제2호부터 제6호까지(도로와 교통 인접, 산악과 급경사 및 원격지, 하천과 수변, 건설과 산업시설, 지하와 밀폐공간)로 정하고 상향 검토를 의무로 함. 등급과 요율 값은 정하지 아니함 (" + D + ").\n"
     "* 발주 단계의 판단과 별도로, 착수 뒤 제237조의 위험성평가 결과 위험이 계획보다 큰 경우에도 다시 검토하게 함. 더 쓴 금액은 제9항 단서로 정산함 (" + D + ").\n"
     "* 무인비행장치 운용 환경(제240조제1항제7호)은 같은 기준 별표 2 비고 제6호와 「항공안전법」이 따로 다루므로 뺌 (" + D + ")."),
]


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    assert by["n6-1-7"]["no"] == 239 and by["n6-2-1"]["no"] == 240 and by["n6-1-4"]["no"] == 237
    todo = 0
    for nid, key, old, new in FIX:
        s = by[nid][key]
        if new in s and old not in s:
            continue
        assert s.count(old) == 1, (nid, key, s.count(old))
        by[nid][key] = s.replace(old, new)
        todo += 1
        print("%-7s %-6s %s\n%14s→ %s" % (nid, key, old[:80], "", new[:80]))
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함." % todo)


if __name__ == "__main__":
    main()
