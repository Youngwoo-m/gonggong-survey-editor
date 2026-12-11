# -*- coding: utf-8 -*-
r"""밀폐공간 특별교육의 시간과 내용을 「산업안전보건법 시행규칙」 별표 4, 별표 5에 맞춘다 (2026. 12. 11.).

  원문 대조(국가법령정보센터, 고용노동부령 제490호, 별표 4는 2026. 12. 2. 개정)
  - 별표 4 제1호라목: 특별교육 16시간 이상(최초 작업 전 4시간 이상, 12시간은 3개월 안 분할),
    일용근로자 등 2시간 이상, 단기간 또는 간헐적 작업 2시간 이상. 제1호의2라목: 관리감독자도 같음
  - 별표 5 제1호라목 제34호(밀폐공간에서의 작업): 장비, 설비 및 시설 등의 안전점검에 관한 사항 등 6개
  ㉠ 별표 55 제3호바목에 밀폐공간 특별교육의 시간과 내용을 시행규칙 별표를 가리켜 정함
  ㉡ 제245조제4항에 「장비, 설비 및 시설 등의 안전점검」 호를 더함(그 밖의 호는 제11호로)

  python scripts\draft2025_rev2_safety_special_edu.py            보기만
  python scripts\draft2025_rev2_safety_special_edu.py --write    적용 (이미 적용되었으면 멈춤)

적용 뒤 별표 55 파일은 gen_annex_files.py --only work2:별표:55 로 다시 짓는다.
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
D = " (2026. 12. 11.)."
L = "「산업안전보건법 시행규칙」"

FIX = [
    ("nanx-별표-10", "body",
     "  바. 밀폐공간 작업의 안전교육과 긴급 구조훈련은 제245조제4항과 제5항에서 정하는 바에 따른다.",
     "  바. 밀폐공간 작업의 안전교육과 긴급 구조훈련은 제245조제4항과 제5항에서 정하는 바에 따른다. "
     "이 경우 밀폐공간 작업에 종사하는 작업자와 감시인은 " + L + " 별표 4 제1호라목과 제1호의2라목의 특별교육 시간 이상 "
     "교육을 받고, 그 내용은 같은 규칙 별표 5 제1호라목 제34호를 포함한다."),
    ("nanx-별표-10", "reason",
     "* 제2호나목의 환경 예시가 제240조제1항의 일곱 가지 구분 이름과 달라 그 구분을 가리키게 고침 (2026. 12. 10.).",
     "* 제2호나목의 환경 예시가 제240조제1항의 일곱 가지 구분 이름과 달라 그 구분을 가리키게 고침 (2026. 12. 10.).\n"
     "* 제3호바목에 밀폐공간 작업의 특별교육 시간과 내용을 " + L + " 별표 4 제1호라목, 제1호의2라목과 별표 5 제1호라목 제34호를 가리켜 정함. "
     "시간 값은 옮겨 적지 아니하여 시행규칙이 바뀌어도 이 표를 고치지 아니하게 함" + D),
    ("n6-3-1", "body",
     "9. 대피용 기구의 위치 및 사용방법\n10. 그 밖의 안전보건상 조치 등",
     "9. 대피용 기구의 위치 및 사용방법\n10. 장비, 설비 및 시설 등의 안전점검\n11. 그 밖의 안전보건상 조치 등"),
    ("n6-3-1", "reason",
     "제5항의 긴급 구조훈련을 6개월마다 1회 이상 하고 기록을 보존하게 함(제640조) (2026. 12. 10.).",
     "제5항의 긴급 구조훈련을 6개월마다 1회 이상 하고 기록을 보존하게 함(제640조) (2026. 12. 10.).\n"
     "* 제4항에 제10호 「장비, 설비 및 시설 등의 안전점검」을 더하여 " + L + " 별표 5 제1호라목 제34호의 교육내용과 맞춤" + D),
]


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    todo = 0
    for nid, key, old, new in FIX:
        s = by[nid].get(key) or ""
        if new in s:
            continue
        assert s.count(old) == 1, (nid, key, s.count(old), old[:40])
        by[nid][key] = s.replace(old, new)
        todo += 1
        print("%-14s %-6s %s" % (nid, key, new.splitlines()[-1][:100]))
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함. 별표 55 는 gen_annex_files.py --only work2:별표:55 로 다시 지으십시오." % todo)


if __name__ == "__main__":
    main()
