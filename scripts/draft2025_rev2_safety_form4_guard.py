# -*- coding: utf-8 -*-
r"""개정안 2판 별지 제4호(안전관리비 사용내역서)의 용도 구분 제1호에 안전요원을 더하여
제239조제6항제1호(안전관리책임자, 감시인 및 안전요원의 인건비)와 맞춘다 (2026. 12. 11.).

  python scripts\draft2025_rev2_safety_form4_guard.py            보기만
  python scripts\draft2025_rev2_safety_form4_guard.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
NID = "nanx-별지-1"
OLD = "    1. 안전관리책임자와 감시인의 인건비 (겸하는 경우 종사 비율)\n"
NEW = "    1. 안전관리책임자, 감시인 및 안전요원의 인건비 (겸하는 경우 종사 비율)\n"
REASON = ("\n* 용도 구분 제1호에 안전요원을 더하여 제239조제6항제1호(안전관리책임자, 감시인 및 안전요원의 인건비)와 "
          "맞춤 (2026. 12. 11.).")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    node = {n["id"]: n for n in walk(doc["next"][0]["tree"])}[NID]
    b = node["body"]
    if NEW in b:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    assert b.count(OLD) == 1
    node["body"] = b.replace(OLD, NEW)
    node["reason"] = (node.get("reason") or "").rstrip("\n") + REASON
    print(NEW)
    if not WRITE:
        print("적용하려면 --write 를 붙이십시오.")
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함.")


if __name__ == "__main__":
    main()
