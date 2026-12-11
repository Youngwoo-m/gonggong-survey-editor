# -*- coding: utf-8 -*-
r"""개정안 2판 제237조제2항(안전관리계획의 기재 사항)에 제7호 수행자의 업종과 적용 교육을 신설한다 (2026. 12. 11.).

  근거(2026. 12. 11. 국가법령정보센터, 통계분류포털 확인)
  - 「산업안전보건법 시행령」 제2조제2항: 사업의 분류는 「통계법」에 따라 고시한 한국표준산업분류에 따름
  - 측량업(72921, 중분류 72)은 시행령 별표 1 제2호사목의 사업이어서 법 제29조제1항과 제2항이 적용되지
    아니하고 제3항의 특별교육만 적용됨. 건설업으로 분류되는 사업체는 제29조 전부가 적용됨
  - 같은 측량 작업이라도 수행자의 업종에 따라 교육 적용 범위가 달라지므로, 시행자가 제8항의 검토에서
    별표 55 제1호나목의 교육 갈음이 맞는지 볼 수 있게 함
  협의자료의 연구진 가안 문구를 그대로 반영함(발주처 협의 전 연구진 문안).

  python scripts\draft2025_rev2_safety_plan_industry.py            보기만
  python scripts\draft2025_rev2_safety_plan_industry.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
NID = "n6-1-4"
OLD = "6. 비상연락체계, 대피 방향 및 집결지\n"
ITEM = ("7. 수행자의 업종(「통계법」에 따라 고시된 한국표준산업분류에 따른다)과 그 업종에 적용되는 "
        "「산업안전보건법」에 따른 안전보건교육의 종류\n")
REASON = ("\n* 제2항제7호를 신설하여 안전관리계획에 수행자의 업종과 그 업종에 적용되는 안전보건교육을 적게 함. "
          "측량업(한국표준산업분류 72921)은 「산업안전보건법 시행령」 별표 1 제2호사목에 따라 같은 법 "
          "제29조제3항의 특별교육만 적용되나, 건설업으로 분류되는 사업체는 제29조 전부가 적용되므로, "
          "시행자가 제8항의 검토에서 별표 55 제1호나목의 교육 갈음이 맞는지 볼 수 있게 함 (2026. 12. 11.).")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    node = {n["id"]: n for n in walk(doc["next"][0]["tree"])}[NID]
    body = node["body"]
    if ITEM in body:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    assert body.count(OLD) == 1 and "\n7. " not in body
    node["body"] = body.replace(OLD, OLD + ITEM)
    node["reason"] = (node.get("reason") or "").rstrip("\n") + REASON
    print(node["body"].split("③")[0])
    if not WRITE:
        print("적용하려면 --write 를 붙이십시오.")
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함.")


if __name__ == "__main__":
    main()
