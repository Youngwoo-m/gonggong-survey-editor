# -*- coding: utf-8 -*-
r"""공간정보품질관리원 공지(idx=565785, 국토지리정보원 기획정책과-7484, 2026. 12. 8.) 첨부 검토 결과를
개정안 2판 제239조와 별지 제4호에 반영한다 (2026. 12. 11.).

  1. 「측량대가의 기준」 고시 번호를 제2026-5753호로 고침
     (국가법령정보센터 현행본과 공문 본문이 제2026-5753호, 붙임 고시문만 제2026-5759호)
  2. 제239조제9항: 쓰지 아니한 금액과 제7항을 위반하여 쓴 금액의 감액, 반환을 더함
     (공문 붙임5 Q&A 및 업무수행 지침(안) 제24조제3항)
  3. 제239조제6항: 안전보건진단과 작업환경측정 비용을 제9호로 더하고 「그 밖에」를 제10호로 옮김
     (업무수행 지침(안) 제22조제3호)
  4. 별지 제4호의 용도 구분과 정산 칸을 위 개정에 맞춤
  1판(doc["tree"])은 고치지 아니함.

  python scripts\draft2025_rev2_safety_siqms565785.py            보기만
  python scripts\draft2025_rev2_safety_siqms565785.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
OLDNO, NEWNO = "제2026-5759호", "제2026-5753호"

A239 = [
    ("9. 그 밖에 작업자의 안전 확보를 위하여 시행자가 인정하는 비용\n",
     "9. 「산업안전보건법」 제47조에 따른 안전보건진단과 같은 법 제125조에 따른 작업환경측정에 드는 비용\n"
     "10. 그 밖에 작업자의 안전 확보를 위하여 시행자가 인정하는 비용\n"),
    ("⑨ 안전관리비는 사업이 끝날 때 실제로 납부, 지출, 부담한 객관적인 서류를 근거로 정산한다. 다만,",
     "⑨ 안전관리비는 사업이 끝날 때 실제로 납부, 지출, 부담한 객관적인 서류를 근거로 정산하며, "
     "쓰지 아니한 금액과 제7항을 위반하여 쓴 금액은 감액하거나 반환하게 한다. 다만,"),
]
R239 = ("\n* 「측량대가의 기준」 고시 번호를 국가법령정보센터 현행본과 국토지리정보원 공문(기획정책과-7484, 2026. 12. 8.)에 "
        "맞추어 제2026-5753호로 고침 (2026. 12. 11.)."
        "\n* 같은 공문 붙임의 「안전관리비 적용 관련 Q&A」와 「측량 안전관리 업무수행 지침(안)」 제24조제3항이 "
        "쓰지 아니하였거나 목적 외로 쓴 안전관리비를 감액, 반환하게 하므로, 제9항에 감액과 반환을 더함 (2026. 12. 11.)."
        "\n* 같은 지침(안) 제22조제3호가 안전보건진단비와 작업환경측정비를 사용 항목으로 두므로, 제6항제9호로 더하고 "
        "「그 밖에」 비용을 제10호로 옮김 (2026. 12. 11.).")

AFORM = [
    ("    9. 그 밖에 시행자가 인정한 비용 (인정한 문서의 번호를 적는다)\n",
     "    9. 안전보건진단과 작업환경측정\n"
     "    10. 그 밖에 시행자가 인정한 비용 (인정한 문서의 번호를 적는다)\n"),
    ("(제1호부터 제9호까지)", "(제1호부터 제10호까지)"),
    ("  다. 반납할 금액 〔0,000,000원〕",
     "  다. 감액하거나 반환할 금액(제239조제9항: 쓰지 아니한 금액과 용도 밖에 쓴 금액) 〔0,000,000원〕"),
]
RFORM = ("\n* 「측량대가의 기준」 고시 번호를 제2026-5753호로 고침 (2026. 12. 11.)."
         "\n* 제239조제6항제9호(안전보건진단과 작업환경측정) 신설과 제9항의 감액, 반환에 맞추어 "
         "용도 구분과 정산 칸을 고침 (2026. 12. 11.).")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def apply(node, pairs, reason):
    b = node["body"]
    for o, n in pairs:
        assert b.count(o) == 1, o
        b = b.replace(o, n)
    node["body"] = b
    node["reason"] = (node.get("reason") or "").replace(OLDNO, NEWNO).rstrip("\n") + reason


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    nodes = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    a, f = nodes["n6-1-7"], nodes["nanx-별지-1"]
    if "10. 그 밖에 작업자의 안전" in a["body"]:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    apply(a, A239, R239)
    apply(f, AFORM, RFORM)
    left = sum((n.get(k) or "").count(OLDNO) for n in nodes.values() for k in ("body", "reason"))
    assert left == 0, left
    print(a["body"].split("⑥")[1])
    print("----")
    i = f["body"].find("용도 구분은"); print(f["body"][i:i + 900])
    if not WRITE:
        print("적용하려면 --write 를 붙이십시오.")
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함.")


if __name__ == "__main__":
    main()
