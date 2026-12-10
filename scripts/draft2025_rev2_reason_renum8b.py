# -*- coding: utf-8 -*-
r"""개정안 2판 사유 글에 남은 옛 조 번호를 더 고친다 (draft2025_rev2_reason_renum8.py 의 다음).

  ㉠ 조 스스로의 번호: 「현행 규정에 없던 사항을 제N조로 새로 정한다」의 N 이
     그 조의 지금 번호와 다른 10개 조 (제135조, 제137조~제139조, 제229조~제232조,
     제238조, 제246조). 앞선 재번호 때부터 남은 것도 있음.
  ㉡ 제목을 함께 적은 인용 가운데 그 제목의 조가 지금 다른 번호에 있는 것
     (밀폐공간 작업의 원칙 제241조, 밀폐공간 안전작업절차 제242조, 안전교육 및 훈련
     제245조, 토지구획정리측량 정의 제180조).
  ㉢ 안전관리 편의 범위 인용: 밀폐공간 제241조~제244조, 감시인 배치 사유의
     제242조제8항, 별지 안전관리비 사용내역서 사유의 제239조제10항.
  현행 번호(「현행 제N조」, 현행 규정 절)는 고치지 아니한다.

  python scripts\draft2025_rev2_reason_renum8b.py            보기만
  python scripts\draft2025_rev2_reason_renum8b.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "data", "draft2025.json")
WRITE = "--write" in sys.argv

FIX = [
    ("n6-2-1", "지하ㆍ밀폐공간 환경은 제231조부터 제234조까지를 따르게 함", "지하ㆍ밀폐공간 환경은 제241조부터 제244조까지를 따르게 함"),
    ("a194", "(제176조를 제232조제8항으로)", "(제176조를 제242조제8항으로)"),
    ("nanx-별지-1", "인용을 제231조제10항(서식)", "인용을 제239조제10항(서식)"),
    ("del-jo-175", "제232조(밀폐공간 안전작업절차)", "제242조(밀폐공간 안전작업절차)"),
    ("del-jo-176", "제232조(밀폐공간 안전작업절차)", "제242조(밀폐공간 안전작업절차)"),
    ("del-jo-178", "제231조(밀폐공간 작업의 원칙)", "제241조(밀폐공간 작업의 원칙)"),
    ("del-jo-171", "제235조(안전교육 및 훈련)", "제245조(안전교육 및 훈련)"),
    ("del-jo-173", "제235조(안전교육 및 훈련)", "제245조(안전교육 및 훈련)"),
    ("del-jo-140", "정의를 제170조(정의)", "정의를 제180조(정의)"),
    ("del-jo-149", "정의를 제170조(정의)", "정의를 제180조(정의)"),
    ("del-jo-153", "정의를 제170조(정의)", "정의를 제180조(정의)"),
    ("del-jo-160", "정의를 제170조(정의)", "정의를 제180조(정의)"),
]
EXPECT = {180: "정의", 239: "안전관리비의 계상 및 사용", 241: "밀폐공간 작업의 원칙",
          242: "밀폐공간 안전작업절차", 244: "사고 시 대피 및 구조 등", 245: "안전교육 및 훈련"}
SELF = re.compile(r"(현행 규정에 없던 사항을 )제(\d+)조(로 새로 정한다)")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    tree = doc["next"][0]["tree"]
    by = {n["id"]: n for n in walk(tree)}
    no = {n["no"]: n["title"] for n in walk(tree) if n.get("level") == "조" and n.get("no")}
    for k, v in EXPECT.items():
        assert no.get(k) == v, (k, no.get(k))
    todo = 0
    for n in walk(tree):
        if n.get("level") != "조" or not n.get("no") or not n.get("reason"):
            continue
        r = n["reason"]
        r2 = SELF.sub(lambda m: m.group(1) + "제%d조" % n["no"] + m.group(3)
                      if int(m.group(2)) != n["no"] else m.group(0), r)
        if r2 != r:
            print("%-11s 제%s조(%s) 스스로의 번호" % (n["id"], n["no"], n["title"]))
            n["reason"] = r2
            todo += 1
    for nid, old, new in FIX:
        r = by[nid]["reason"]
        if new in r and old not in r:
            continue
        assert r.count(old) == 1, (nid, old, r.count(old))
        by[nid]["reason"] = r.replace(old, new)
        todo += 1
        print("%-11s %s  →  %s" % (nid, old, new))
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳을 고쳤습니다." % todo)


if __name__ == "__main__":
    main()
