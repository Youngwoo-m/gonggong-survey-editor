# -*- coding: utf-8 -*-
"""개정안 2판 제150조(준공 후 측량) 사유가 제90조 표의 값을 옮겨 적지 않게 고친다 (2026-12-13).

- 지형도 정확도 연구진 최종안(2026. 12. 13.)이 제90조 표의 값과 지표를 바꾸므로,
  제2항 후단 사유에 적은 1/500, 1/1,000 값과 95% 환산값을 빼고 제90조를 따른다고만 적는다.
- 관련 근거의 준공도면 지침에 2026. 12. 8. 일부개정(고시 제2026-5880호) 사실을 더한다.

기본 실행은 보기만 한다. --write 로 적용. 이미 적용되었으면 멈춘다.
"""
import json, sys, io

PATH = "data/draft2025.json"

OLD_101 = ("* 제2항 후단 —— 지상현황측량을 준용하는 세부측량은 축척 500분의 1 지형도를 작성하는 기준으로 하고 "
           "정확도도 제90조 표의 축척 500분의 1 기준(수평위치 0.25m, 표고점 0.25m)으로 함.")
NEW_101 = ("* 제2항 후단 —— 지상현황측량을 준용하는 세부측량은 축척 500분의 1 지형도를 작성하는 기준으로 하고 "
           "정확도도 제90조 표의 축척 500분의 1 기준으로 함. 값은 제90조에 따르며 이 조에 옮겨 적지 아니함.")
OLD_TAIL = ("준공도면 지침의 1:1,200 축척은 제90조 표에 없고, 1/1,000 기준(수평위치 0.70m, 95% 환산 약 1.21m)은 "
            "도로 현황측량 제161조제5항의 최종 위치정확도(0.30m, 95%)보다 크게 느슨함. 1/500 기준도 95%로 환산하면 "
            "수평 약 0.43m(표 값을 원형 평균제곱근오차로 볼 때, 축별 값으로 보면 약 0.61m)로 제161조보다 느슨하나 "
            "가장 가까운 행임. 2026. 12. 9. 결정.")
NEW_TAIL = ("준공도면 지침의 1:1,200 축척은 제90조 표에 없음. 2026. 12. 9. 결정.")
OLD_88 = "* 국토지리정보원 「수치지도 수정용 건설공사준공도면 작성에 관한 지침」(제2023-3720호)."
NEW_88 = ("* 국토지리정보원 「수치지도 수정용 건설공사준공도면 작성에 관한 지침」(제2023-3720호, "
          "2026. 12. 8. 고시 제2026-5880호로 일부개정, 개정 내용은 확인 필요).")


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
    n = hit[0]
    r = n["reason"]
    if NEW_88 in r and NEW_TAIL in r and OLD_101 not in r:
        print("이미 적용됨")
        return
    for o in (OLD_101, OLD_TAIL, OLD_88):
        assert r.count(o) == 1, ("찾지 못함", o[:40])
    r2 = r.replace(OLD_101, NEW_101).replace(OLD_TAIL, NEW_TAIL).replace(OLD_88, NEW_88)
    print("제150조 사유", len(r), "->", len(r2))
    if not write:
        print("(보기만 함. --write 로 적용)")
        return
    # 원본 서식을 지키려고 문자열 치환으로 바꾼다
    for o, nw in ((OLD_101, NEW_101), (OLD_TAIL, NEW_TAIL), (OLD_88, NEW_88)):
        oj = json.dumps(o, ensure_ascii=False)[1:-1]
        nj = json.dumps(nw, ensure_ascii=False)[1:-1]
        assert raw.count(oj) == 1, ("원문 JSON 에서 찾지 못함", o[:40])
        raw = raw.replace(oj, nj)
    json.loads(raw)
    io.open(PATH, "w", encoding="utf-8", newline="").write(raw)
    print("적용함")


if __name__ == "__main__":
    main()
