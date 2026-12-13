# -*- coding: utf-8 -*-
r"""안전관리 반영분 재검토(2026. 12. 13.)에서 나온 세 가지를 고친다.

  1. 개정안 2판 제239조제9항: 감액과 반환의 주체(시행자)를 밝힘
  2. 개정안 2판 별지 제4호 기재 요령 가목: 「제3호의 인건비」를 「3. 사용내역의 제1호 인건비」로 고쳐
     조문의 호로 읽히지 않게 함
  3. 개정안 버전 1의 개정 사유에 남은 「측량대가의 기준」 고시 번호 제2026-5759호를 제2026-5753호로 고침
     (국가법령정보센터 현행본, 국토지리정보원 기획정책과-7484)

  python scripts\draft2025_rev2_safety_review1213.py            보기만
  python scripts\draft2025_rev2_safety_review1213.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
OLDNO, NEWNO = "제2026-5759호", "제2026-5753호"

O9 = "정산하며, 쓰지 아니한 금액과 제7항을 위반하여 쓴 금액은 감액하거나 반환하게 한다. 다만,"
N9 = "정산하며, 시행자는 쓰지 아니한 금액과 제7항을 위반하여 쓴 금액을 감액하거나 반환하게 하여야 한다. 다만,"
R9 = "\n* 제9항의 감액과 반환을 시행자가 하도록 주체를 밝힘 (2026. 12. 13.)."
OF = "  가. 제3호의 인건비는"
NF = "  가. 3. 사용내역의 제1호 인건비는"
RF = ("\n* 기재 요령 가목의 「제3호의 인건비」가 조문의 호로 읽히지 않도록 「3. 사용내역의 제1호 인건비」로 고침 "
      "(2026. 12. 13.).")
R1 = "\n* 「측량대가의 기준」 고시 번호를 국가법령정보센터 현행본에 맞추어 제2026-5753호로 고침 (2026. 12. 13.)."


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def sub(node, k, o, n):
    assert node[k].count(o) == 1, (node["id"], o)
    node[k] = node[k].replace(o, n)


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    v2 = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    a, f = v2["n6-1-7"], v2["nanx-별지-1"]
    if N9 in a["body"]:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    sub(a, "body", O9, N9)
    a["reason"] = a["reason"].rstrip("\n") + R9
    sub(f, "body", OF, NF)
    f["reason"] = f["reason"].rstrip("\n") + RF
    hit = []
    for n in walk(doc["tree"]):
        if OLDNO in (n.get("reason") or ""):
            n["reason"] = n["reason"].replace(OLDNO, NEWNO).rstrip("\n") + R1
            hit.append(n["id"])
        assert OLDNO not in (n.get("body") or "")
    print("제239조⑨:", a["body"][a["body"].index("⑨"):a["body"].index("⑩")])
    print("별지 제4호:", NF)
    print("버전 1 고시 번호:", hit)
    if not WRITE:
        print("적용하려면 --write 를 붙이십시오.")
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함.")


if __name__ == "__main__":
    main()
