# -*- coding: utf-8 -*-
r"""별표 55 제1호나목의 「산업안전보건법 교육으로 갈음」 범위를 측량업에 맞춘다 (2026. 12. 11.).

  확인(국가법령정보센터, 통계분류포털, 2026. 12. 11.)
  - 한국표준산업분류(11차) 측량업 72921 은 중분류 72 「건축 기술, 엔지니어링 및 기타 과학기술 서비스업」
  - 「산업안전보건법 시행령」 별표 1 제2호사목: 이 사업에는 법 제29조(제3항 추가교육 제외)와 제30조를 적용하지 아니함
  - 따라서 측량업은 정기교육과 채용 시, 작업내용 변경 시 교육이 적용되지 아니하고 특별교육(법 제29조제3항)만 적용됨
  - 시행규칙 별표 4 비고 제3호의 교육시간 감경(시행령 별표 1 제1호 사업 등)에는 해당하지 아니함

  python scripts\draft2025_rev2_safety_edu_scope.py            보기만
  python scripts\draft2025_rev2_safety_edu_scope.py --write    적용 (이미 적용되었으면 멈춤)

적용 뒤 별표 55 파일은 gen_annex_files.py --only work2:별표:55 로 다시 짓는다.
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
NID = "nanx-별표-10"
FIX = [
    ("body",
     "그 법에서 정하는 교육으로 이 표의 교육을 갈음할 수 있다. 이 경우 갈음한 내용을 안전관리 기록부에 적는다.",
     "그 법에서 정하는 교육으로 이 표의 교육을 갈음할 수 있다. 다만, 한국표준산업분류의 측량업은 「산업안전보건법 시행령」 별표 1 제2호에 따라 "
     "같은 법 제29조제1항과 제2항의 교육이 적용되지 아니하므로, 같은 조 제3항의 교육(특별교육)으로 갈음하는 경우에 한한다. "
     "이 경우 갈음한 내용을 안전관리 기록부에 적는다."),
    ("reason",
     "시간 값은 옮겨 적지 아니하여 시행규칙이 바뀌어도 이 표를 고치지 아니하게 함 (2026. 12. 11.).",
     "시간 값은 옮겨 적지 아니하여 시행규칙이 바뀌어도 이 표를 고치지 아니하게 함 (2026. 12. 11.).\n"
     "* 제1호나목에 측량업의 갈음 범위를 밝힘. 측량업(한국표준산업분류 72921)은 「산업안전보건법 시행령」 별표 1 제2호사목의 사업이어서 "
     "같은 법 제29조제1항과 제2항(정기교육, 채용 시와 작업내용 변경 시 교육)이 적용되지 아니하고 제3항의 특별교육만 적용됨. "
     "같은 법 시행규칙 별표 4 비고 제3호의 교육시간 감경 대상에는 해당하지 아니함 (2026. 12. 11.)."),
]


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    node = {n["id"]: n for n in walk(doc["next"][0]["tree"])}[NID]
    todo = 0
    for key, old, new in FIX:
        s = node.get(key) or ""
        if new in s:
            continue
        assert s.count(old) == 1, (key, s.count(old))
        node[key] = s.replace(old, new)
        todo += 1
        print(key, new.splitlines()[-1][:110])
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함. 별표 55 는 gen_annex_files.py --only work2:별표:55 로 다시 지으십시오." % todo)


if __name__ == "__main__":
    main()
