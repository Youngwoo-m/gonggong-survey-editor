# -*- coding: utf-8 -*-
r"""별표 58 제3호와 제4호(지형도 용도)와 제131조가 제90조 최종안의 판정 지표(95퍼센트 신뢰수준
정확도와 최대오차)와 맞게 고친다(지형도 정확도 4차 모의 검토 지적, 2026. 12. 14.).

  별표 58 머리글이 「(평균제곱근오차)」인 칸에 「제90조에 따름」만 두면, 제131조제4항에 따라
  평균제곱근오차를 제90조의 95퍼센트 값과 바로 견주어 수평 1.7308배, 수직 1.9600배 느슨해지고
  최대오차 판정이 빠지는 읽기가 가능함. 이를 막음.
    - 제131조제4항 단서 신설, 제5항 판정 지표를 밝힘
    - 별표 58 제3호, 제4호의 정확도 칸 4곳과 비고 3 (본문, 서식 표 t4321.xml, 별표58.xml)
    - 제131조와 별표 58 사유의 개정 내용에 한 줄씩 더함

  python scripts\draft2025_rev2_dlsm_topo95.py            보기만
  python scripts\draft2025_rev2_dlsm_topo95.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
XMLS = [os.path.join(ROOT, "data", "objects", "reg01", "t4321.xml"),
        os.path.join(ROOT, "data", "objects", "draft2025", "annex", "별표58.xml")]
WRITE = "--write" in sys.argv

OLD3 = "3. 지형도의 정확도와 그 판정은 제90조에 따른다."
NEW3 = ("3. 제3호와 제4호의 정확도는 평균제곱근오차 값으로 판정하지 아니하고, 제90조에 따라 "
        "95퍼센트 신뢰수준으로 환산한 정확도와 최대오차로 판정한다.")
CELL_OLD, CELL_NEW = ">제90조에 따름<", ">제90조에 따름(비고 3)<"
A4_OLD = "비식생 수직정확도와 수평정확도는 별표 58의 값 이내이어야 한다."
A4_NEW = A4_OLD + " 다만, 별표 58 제3호와 제4호의 지형도 용도는 제5항에 따른다."
A5_OLD = "무인비행장치 레이저측량으로 제작한 지형도의 정확도는 제90조에서 정하는 바에 따른다."
A5_NEW = ("무인비행장치 레이저측량으로 제작한 지형도의 정확도는 제90조에 따라 평균제곱근오차를 "
          "95퍼센트 신뢰수준으로 환산한 정확도와 최대오차로 판정한다.")
TAIL = "(연구진 내부 검토, 2026. 12. 9. 정비 사항 반영)."
R131 = ("\n* 지형도 용도는 제4항 단서와 제5항에 따라 제90조의 95퍼센트 신뢰수준 정확도와 최대오차로 "
        "판정하게 하여, 평균제곱근오차를 제90조의 값과 바로 견주어 기준이 느슨해지거나 최대오차 판정이 "
        "빠지는 읽기를 막음(2026. 12. 14.).")
RANX = ("\n* 제3호와 제4호의 정확도 칸과 비고 3에 제90조의 95퍼센트 신뢰수준 정확도와 최대오차로 "
        "판정함을 밝혀, 머리글의 평균제곱근오차와 견주지 않게 함(2026. 12. 14.).")

FIX = [
    ("dlsm-accuracy", "body", A4_OLD, A4_NEW),
    ("dlsm-accuracy", "body", A5_OLD, A5_NEW),
    ("dlsm-accuracy", "reason", TAIL, TAIL + R131),
    ("nanx-별표-dlsm", "body", OLD3, NEW3),
    ("nanx-별표-dlsm", "reason", TAIL, TAIL + RANX),
]


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def apply(src=SRC, xmls=XMLS, write=WRITE):
    doc = json.load(io.open(src, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    if A5_NEW in by["dlsm-accuracy"]["body"]:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    for nid, f, old, new in FIX:
        s = by[nid][f]
        assert s.count(old) == 1, (nid, f, old[:30])
        by[nid][f] = s.replace(old, new)
        print("%-15s %-6s %s" % (nid, f, new.replace(old, "")[:60] or new[:60]))
    out = {}
    for p in xmls:
        x = io.open(p, encoding="utf-8").read()
        assert x.count(CELL_OLD) == 4, (p, x.count(CELL_OLD))
        x = x.replace(CELL_OLD, CELL_NEW)
        if OLD3 in x:
            x = x.replace(OLD3, NEW3)
        out[p] = x
        print(os.path.basename(p), "칸 4곳", "비고 3" if NEW3 in x else "")
    if not write:
        print("\n보기만 함. 적용하려면 --write 를 붙이십시오.")
        return
    io.open(src, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    for p, x in out.items():
        io.open(p, "w", encoding="utf-8", newline="").write(x)
    print("\n고쳤습니다.")


if __name__ == "__main__":
    apply()
